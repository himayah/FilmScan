from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from numpy.typing import NDArray

from filmscan.models.film_format import get_format_spec
from filmscan.models.settings import ProcessingSettings

Quad = NDArray[np.float32]  # shape (4, 2)  四隅座標 (左上, 右上, 右下, 左下)

# ストリップ外形検出(detect_strip_region)に使うダウンサンプリング後の長辺の上限(px)。
# 外形の大まかな矩形を掴むだけの処理なので、フル解像度で行う必要はない。
_DETECTION_MAX_DIM = 1600


def _odd(value: int) -> int:
    """奇数に切り上げる(カーネルサイズなど、奇数が期待される値に使う)。"""
    return value if value % 2 == 1 else value + 1


@dataclass
class DetectedFrame:
    quad: Quad
    index: int


def order_quad_points(pts: np.ndarray) -> np.ndarray:
    """4点を (左上, 右上, 右下, 左下) の順に並べ替える。"""
    pts = np.asarray(pts, dtype=np.float32)
    s = pts.sum(axis=1)
    diff = np.diff(pts, axis=1).ravel()
    top_left = pts[np.argmin(s)]
    bottom_right = pts[np.argmax(s)]
    top_right = pts[np.argmin(diff)]
    bottom_left = pts[np.argmax(diff)]
    return np.array([top_left, top_right, bottom_right, bottom_left], dtype=np.float32)


def _binarize_strip_mask(gray: np.ndarray) -> np.ndarray:
    """ライトボックスの発光面全体(周囲の机などより明るい領域)を検出する二値マスクを作る(発光面=255)。

    ライトボックス上にフィルムを置いて撮影する前提では、フィルムの未露光マージンも
    コマ内部も周囲の机よりは明るく写るため、発光面全体を1つの連結領域として検出すれば
    フィルムストリップの外形にほぼ一致する。コマとマージンの区別は後段の列プロファイル解析で行う。
    """
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, mask = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    # カーネルサイズは短辺の1/20を目安にする(固定値だと解像度によって効き目が変わるため)。
    kernel_size = _odd(max(3, min(gray.shape[:2]) // 20))
    kernel = np.ones((kernel_size, kernel_size), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    return mask


def detect_strip_region(image_rgb: np.ndarray) -> np.ndarray:
    """画像全体からフィルムストリップ全体を囲む最小回転矩形の四隅を返す(元画像座標系)。

    二値化・輪郭抽出はストリップの大まかな外形を掴むだけの処理であり、フル解像度で行う
    必要はない。長辺が `_DETECTION_MAX_DIM` を超える場合はダウンサンプリングしてから検出し、
    得られた四隅座標を元の解像度へスケールし直す。これにより、高解像度画像でも検出処理の
    計算量を抑える。
    """
    gray = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2GRAY)
    longest_side = max(gray.shape[:2])
    scale = min(1.0, _DETECTION_MAX_DIM / longest_side)
    detection_gray = (
        cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        if scale < 1.0
        else gray
    )

    mask = _binarize_strip_mask(detection_gray)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        raise ValueError("フィルムストリップ領域を検出できませんでした")
    largest = max(contours, key=cv2.contourArea)
    rect = cv2.minAreaRect(largest)
    box = cv2.boxPoints(rect)
    if scale < 1.0:
        box = box / scale
    return order_quad_points(box)


def _warp_strip_to_rectangle(image_rgb: np.ndarray, quad: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """ストリップ全体を横長の長方形へ正面化する。戻り値: (正面化画像, 変換行列)。"""
    top_left, top_right, bottom_right, bottom_left = quad
    width_top = np.linalg.norm(top_right - top_left)
    width_bottom = np.linalg.norm(bottom_right - bottom_left)
    height_left = np.linalg.norm(bottom_left - top_left)
    height_right = np.linalg.norm(bottom_right - top_right)

    is_portrait = (height_left + height_right) > (width_top + width_bottom)
    src = np.array([quad[3], quad[0], quad[1], quad[2]], dtype=np.float32) if is_portrait else quad

    width = int(max(width_top, width_bottom))
    height = int(max(height_left, height_right))
    if is_portrait:
        width, height = height, width

    dst = np.array(
        [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]],
        dtype=np.float32,
    )
    matrix = cv2.getPerspectiveTransform(src, dst)
    warped = cv2.warpPerspective(image_rgb, matrix, (width, height))
    return warped, matrix


def _frame_split_positions(warped_gray: np.ndarray, expected_frames: tuple[int, int]) -> list[int]:
    """正面化済みストリップの列方向輝度プロファイルから、コマ境界のx座標を推定する。

    コマ間の未露光マージン(フィルムベース)はライトボックスの光を通しやすく明るく写るため、
    輝度プロファイルの局所極大点を境界候補とする。ストリップ検出時の矩形近似誤差で
    上下端に背景が混入することがあるため、プロファイル計算前に上下を少しクロップする。
    """
    height = warped_gray.shape[0]
    vertical_margin = int(height * 0.15)
    cropped = warped_gray[vertical_margin : height - vertical_margin] if vertical_margin > 0 else warped_gray

    profile = cropped.mean(axis=0).astype(np.float32)
    width = len(profile)
    min_frames, max_frames = expected_frames
    if max_frames <= 1:
        return [0, width]

    kernel_size = _odd(max(3, width // 20))
    smoothed = cv2.GaussianBlur(profile.reshape(1, -1), (kernel_size, 1), 0).ravel()

    min_gap = max(1, width // (max_frames * 3))
    edge_margin = max(1, width // 20)

    candidates = [c for c in _find_plateau_peaks(smoothed) if edge_margin < c[0] < width - edge_margin]
    if not candidates:
        return [0, width]
    candidates.sort(key=lambda c: c[2], reverse=True)  # 突出度(prominence)が高い順

    # 被写体の模様による小さな凹凸(低prominence)をノイズとして除外する。
    # 最も強い境界候補のprominenceを基準に、その一定割合に満たないものは採用しない。
    prominence_threshold = candidates[0][2] * 0.3
    strong_candidates = [c for c in candidates if c[2] >= prominence_threshold]

    selected: list[tuple[int, float]] = []
    for x, v, _prominence in strong_candidates:
        if all(abs(x - sx) >= min_gap for sx, _ in selected):
            selected.append((x, v))
        if len(selected) >= max_frames - 1:
            break

    if not (min_frames - 1) <= len(selected) <= (max_frames - 1):
        return [0, width]

    boundary_positions = sorted(x for x, _ in selected)
    return [0, *boundary_positions, width]


def _find_plateau_peaks(profile: np.ndarray, eps: float = 1e-3) -> list[tuple[int, float, float]]:
    """プロファイルをランレングス圧縮し、両隣のランより真に高い平坦域(山)の中心を極大点として返す。

    単純な `profile[x] >= 隣接値` による判定は、完全に平坦な領域(プラトー)の
    内部すべてを極大点とみなしてしまうため、ランレングス圧縮で1つの山を1候補にまとめる。
    各ピークには突出度(prominence: より高いピークに出会うまでの間の最小値との差)も付与し、
    被写体の模様による小さな凹凸と、コマ間マージンによる大きな山を区別できるようにする。
    """
    n = len(profile)
    if n == 0:
        return []

    runs: list[tuple[int, int, float]] = []
    start = 0
    for i in range(1, n + 1):
        if i == n or abs(float(profile[i]) - float(profile[start])) > eps:
            runs.append((start, i, float(profile[start])))
            start = i

    run_values = [v for _, _, v in runs]
    num_runs = len(runs)

    peaks: list[tuple[int, float, float]] = []
    for idx, (s, e, v) in enumerate(runs):
        prev_v = run_values[idx - 1] if idx > 0 else None
        next_v = run_values[idx + 1] if idx < num_runs - 1 else None
        if not ((prev_v is None or v > prev_v) and (next_v is None or v > next_v)):
            continue

        left_min = v
        for j in range(idx - 1, -1, -1):
            if run_values[j] > v:
                break
            left_min = min(left_min, run_values[j])

        right_min = v
        for j in range(idx + 1, num_runs):
            if run_values[j] > v:
                break
            right_min = min(right_min, run_values[j])

        if idx == 0:
            prominence = v - right_min
        elif idx == num_runs - 1:
            prominence = v - left_min
        else:
            prominence = v - max(left_min, right_min)

        peaks.append(((s + e) // 2, v, prominence))
    return peaks


def detect_frames(image_rgb: np.ndarray, settings: ProcessingSettings) -> list[DetectedFrame]:
    """1枚の撮影画像からフィルムの各コマを検出し、元画像座標系での四隅リストを返す。"""
    spec = get_format_spec(settings.film_format)
    strip_quad = detect_strip_region(image_rgb)
    warped, matrix = _warp_strip_to_rectangle(image_rgb, strip_quad)
    inv_matrix = np.linalg.inv(matrix)

    if spec.frames_per_shot_range == (1, 1):
        split_positions = [0, warped.shape[1]]
    else:
        warped_gray = cv2.cvtColor(warped, cv2.COLOR_RGB2GRAY)
        split_positions = _frame_split_positions(warped_gray, spec.frames_per_shot_range)

    frames: list[DetectedFrame] = []
    height = warped.shape[0]
    frame_order = 0
    for idx in range(len(split_positions) - 1):
        x0, x1 = split_positions[idx], split_positions[idx + 1]
        if x1 - x0 < warped.shape[1] * settings.min_frame_area_ratio:
            continue
        warped_quad = np.array([[x0, 0], [x1, 0], [x1, height], [x0, height]], dtype=np.float32)
        original_quad = cv2.perspectiveTransform(warped_quad.reshape(-1, 1, 2), inv_matrix).reshape(-1, 2)
        frames.append(DetectedFrame(quad=original_quad.astype(np.float32), index=frame_order))
        frame_order += 1

    return frames
