import cv2
import numpy as np
import subprocess
import random
import time
import os
import struct
import signal

THRES = 0.7
_FIFO_PATH = "/data/local/tmp/screen_pipe"

if os.path.exists(_FIFO_PATH):
    try:
        os.unlink(_FIFO_PATH)
    except Exception:
        pass

subprocess.run(["rish", "-c", f"rm -f {_FIFO_PATH} && mkfifo {_FIFO_PATH}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

_SHIZUKU_SHOT_SHELL = subprocess.Popen(
    ["rish"],
    stdin=subprocess.PIPE,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    text=True,
    bufsize=1
)

_SHIZUKU_SHELL = subprocess.Popen(
    ["rish"],
    stdin=subprocess.PIPE,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    text=True,
    bufsize=1
)

class OffsetImg(np.ndarray):
    def __new__(cls, input_array, offset=None):
        obj = np.asanyarray(input_array).view(cls)
        obj._region_offset = offset
        return obj

    def __array_finalize__(self, obj):
        if obj is None: return
        self._region_offset = getattr(obj, '_region_offset', None)

_W, _H = map(int, subprocess.check_output(["rish", "-c", "wm size"], text=True).split()[-1].split('x'))
# _W, _H = 1200, 2670
_RGBA_BUF = np.zeros((_H, _W, 4), dtype=np.uint8)
_BGR_BUF  = np.zeros((_H, _W, 3), dtype=np.uint8)

class TimeoutException(Exception): 
    pass

def _timeout_handler(signum, frame):
    raise TimeoutException()

def cap():
    try:
        _SHIZUKU_SHOT_SHELL.stdin.write(f"screencap {_FIFO_PATH}\n")
        _SHIZUKU_SHOT_SHELL.stdin.flush()
    except Exception as e:
        pass

def shot():
    global _RGBA_BUF, _BGR_BUF
    try:
        signal.signal(signal.SIGALRM, _timeout_handler)
        signal.alarm(2) 
        
        try:
            with open(_FIFO_PATH, "rb") as f:
                header = bytearray()
                while len(header) < 12:
                    chunk = f.read(12 - len(header))
                    if not chunk:
                        break
                    header.extend(chunk)
                    
                if len(header) < 12:
                    return None
                    
                w, h, fmt = struct.unpack("<III", header)
                pure_size = w * h * 4
                
                raw = bytearray()
                while len(raw) < pure_size:
                    chunk = f.read(pure_size - len(raw))
                    if not chunk:
                        break
                    raw.extend(chunk)
        finally:
            signal.alarm(0)
            
        if len(raw) < pure_size:
            return None
            
        raw_view = np.frombuffer(raw, dtype=np.uint8)
        
        if _RGBA_BUF.shape[0] != h or _RGBA_BUF.shape[1] != w:
            _RGBA_BUF = np.zeros((h, w, 4), dtype=np.uint8)
            _BGR_BUF = np.zeros((h, w, 3), dtype=np.uint8)
            
        _RGBA_BUF.reshape(-1)[:] = raw_view
        cv2.cvtColor(_RGBA_BUF, cv2.COLOR_RGBA2BGR, dst=_BGR_BUF)
        return _BGR_BUF

    except TimeoutException:
        _SHIZUKU_SHELL.stdin.write(f"pkill -9 screencap && rm -f {_FIFO_PATH} && mkfifo {_FIFO_PATH}\n")
        _SHIZUKU_SHELL.stdin.flush()
        print(f"【截图异常】正在修复")
        return None
    except Exception as e:
        return None

def shot2(base_img, region=None):
    if base_img is None:
        return None
    if region:
        x, y, rw, rh = region
        x1, y1 = max(0, x), max(0, y)
        x2, y2 = min(x + rw, _W), min(y + rh, _H)
        cropped_view = base_img[y1:y2, x1:x2].copy()
        return OffsetImg(cropped_view, offset=(x1, y1))
    return base_img

_CACHE = {}
_CACHE_RESIZED = {}

def load(path):
    if path in _CACHE:
        return _CACHE[path]
    tmp = cv2.imread(path, cv2.IMREAD_COLOR)
    if tmp is None:
        raise FileNotFoundError(path)
    _CACHE[path] = tmp
    return tmp

def find(scr, tmp, th=THRES, scale=0.5):
    if scr is None or tmp is None:
        return None
        
    if scale != 1.0:
        scr_resized = cv2.resize(scr, (0, 0), fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        
        tmp_cache_key = None
        for path, img in _CACHE.items():
            if img is tmp:
                tmp_cache_key = (path, scale)
                break
                
        if tmp_cache_key:
            if tmp_cache_key in _CACHE_RESIZED:
                tmp_resized = _CACHE_RESIZED[tmp_cache_key]
            else:
                tmp_resized = cv2.resize(tmp, (0, 0), fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
                _CACHE_RESIZED[tmp_cache_key] = tmp_resized
        else:
            tmp_resized = cv2.resize(tmp, (0, 0), fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
    else:
        scr_resized = scr
        tmp_resized = tmp

    res = cv2.matchTemplate(scr_resized, tmp_resized, cv2.TM_CCOEFF_NORMED)
    _, val, _, loc = cv2.minMaxLoc(res)
    
    if val < th:
        return None

    shape_len = len(tmp_resized.shape)
    h_res, w_res = tmp_resized.shape[:2]
    
    matched_sub_img = scr_resized[loc[1]:loc[1]+h_res, loc[0]:loc[0]+w_res]
    
    color_diff = cv2.mean(cv2.absdiff(matched_sub_img, tmp_resized))
    avg_diff = sum(color_diff[:3]) / 3.0 if shape_len == 3 else color_diff[0]
    
#    print(f"相似度: {val * 100:.2f}%，{avg_diff:.2f}")

#    max_allowed_diff = 255.0 * (1.0 - th) * th
    max_allowed_diff = max(5.0, 35.0 - (th - 0.7) * 100)    

    if avg_diff > max_allowed_diff:
        return None

    rel_x = loc[0] + w_res // 2
    rel_y = loc[1] + h_res // 2

    if scale != 1.0:
        rel_x = int(rel_x / scale)
        rel_y = int(rel_y / scale)

    offset = getattr(scr, '_region_offset', None)
    if offset:
        return rel_x + offset[0], rel_y + offset[1]
        
    return rel_x, rel_y

def tap(x, y, rnd=30):
    if rnd:
        x += random.randint(-rnd, rnd)
        y += random.randint(-rnd, rnd)
    t = random.randint(10, 50)
    rx = random.randint(-5, 5)
    ry = random.randint(-2, 2)
    _SHIZUKU_SHELL.stdin.write(f"input swipe {x} {y} {x + rx} {y + ry} {t}\n")
    _SHIZUKU_SHELL.stdin.flush()
