import threading

class Hub:
    def __init__(self):
        self._workers = []      
        self._scr = None        
        self._lock = threading.Lock()
        
        self._ev_start = threading.Event()
        self._ev_click = threading.Event()
        self._barrier = None

    def reg(self, name, func):
        self._workers.append((name, func))

    def open(self):
        if not self._workers:
            return
        self._barrier = threading.Barrier(len(self._workers) + 1)
        for name, func in self._workers:
            threading.Thread(target=self._loop, args=(name, func), daemon=True).start()
        print(f"--- 引擎已就绪，并行数: {len(self._workers)} ---")

    def tick(self, scr):
        with self._lock:
            self._scr = scr
        
        self._ev_click.clear() 
        self._ev_start.set()   

        self._barrier.wait()   
        self._ev_start.clear() 

        return self._ev_click.is_set()

    def _loop(self, name, func):
        while True:
            self._ev_start.wait() 
            
            if self._ev_click.is_set():
                self._barrier.wait()
                continue

            with self._lock:
                scr_copy = self._scr

            try:
                if func(scr_copy, self._ev_click):
                    self._ev_click.set() 
            except Exception as e:
                print(f"[{name}] 异常: {e}")

            self._barrier.wait()
