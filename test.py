import time
import random
from hub import Hub
from main import load, shot, shot2, find, tap

A = load("/storage/emulated/0/Download/termux_img/termux.jpg")
# B= load(xxx/xxx.jpg)

def job_A(scr, ev_click):
    t_start = time.perf_counter()
    scr0 = shot2(scr,(900,900,300,900))
    t_end1 = time.perf_counter()
    print(f"裁剪耗时: {t_end1 - t_start:.3f}s")
    pos = find(scr0, A, th=0.8)
    t_end2 = time.perf_counter()
    print(f"识别耗时: {t_end2 - t_end1:.3f}s")
    
    if pos is not None and not ev_click.is_set():
        t_end3 = time.perf_counter()
        ev_click.set()
        tap(*pos)
        t_end4 = time.perf_counter()
        print(f"点击耗时: {t_end4 - t_end3:.3f}s")
        print("【termux】识别成功并点击")
        time.sleep(random.uniform(0.3, 0.5))
        return True
    time.sleep(random.uniform(0.3, 0.5))
    return False

# def job_B(scr, ev_click):

if __name__ == "__main__":
    h = Hub()
    h.reg("A", job_A)
# 多线程任务在此添加
#    h.reg("B", job_B)
    h.open()

    while True:
        try:
            t0 = time.perf_counter()
            scr = shot()
            t1 = time.perf_counter()
            
            if scr is None:
                time.sleep(1) 
                continue

            h.tick(scr)
            
            # 主线程只打印截图时间，识别时间看上面子线程的打印
            print(f"截图耗时: {t1 - t0:.3f}s")
            print("-" * 30)

        except KeyboardInterrupt:
            print("\n脚本已手动退出")
            break
