## 免root手机按键精灵脚本，基于termux（opencv） + shizuku（adb），支持Android 11+

#### 1.github 下载安装 termux

#### 2.github 下载安装 shizuku

#### 3.按照shizuku文档迁移rish与rish.dex到termux

#### 4.配置shizuku与手机开发者选项的无线调试与usb调试（支持模拟按键），启动shizuku服务

#### 5.termux安装x11-repo与opencv
```shell
# 添加文件权限
termux-setup-storage
# 先安装x11-repo，opencv在x11-repo包里
pkg install x11-repo
# 安装python
pkg install python
# 安装opencv，使用时可能需要其他依赖包，根据错误提示用pkg install安装依赖包即可
pkg install opencv-python
```

#### 6.使用按键精灵，实现业务只需要根据test.py实现自己的脚本即可
##### test.py 测试脚本（业务脚本），作为业务脚本模板使用，需要修改下面三个位置实现自己的业务
```shell
# 添加模板图
B= load(xxx/xxx.jpg)
# 添加任务
def job_B(scr, ev_click):
    ... # 业务详情
# 放入线程池
h.reg("B", job_B)
```
##### main.py 识图脚本，包括:
    load()  加载模板图
    cap()   截图
    shot()  获取截图
    shot2() 裁剪截图
    find()  截图中寻找模板图
    tap()   带偏移的点击

##### hub.py 线程池脚本，用于一次截图多个模板图同时匹配
1) 支持熔断，业务脚本（test.py）实现示例
```shell
# job_A通知其他线程熔断
ev_click.set()
# 被通知线程接收熔断信号提前结束任务
if ev_click.is_set():
    return False
```
#### 7.全流程
```shell
循环开始 ←---------
↓                                                              ↓-----------
shot() 获取全图   ←-------------------------------------------cap() 截图    ↑ 
↓-------多线程-------                                           ↓-----------
job_A               job_B
↓                   ↓
shot2()             shot2() 裁剪全图为范围截图，可选
↓                   ↓                           
load()              load()  加载模板图
↓                   ↓
find()              find() 范围截图里找模板图
↓                   ↓
tap()               tap() 点击
↓
循环继续 ---------→
```

#### 8.启动和停止脚本
```shell
# 仿照test.py实现自己的业务脚本
# 1.在手机相册裁剪模板图，放在termux可读取地方（~/storage）
# 2.改业务脚本，加载模板图
# 3.改业务脚本，实现job_XXX
# 4.改业务脚本，将job_XXX加入线程池
# 5.启动脚本
python test.py
# 退出
ctrl + c
```

#### 9.注意事项
1）main.py中_W, _H = 1200, 2670使用前需要修改，使用下面命令在termux获取手机实际分辨率
```shell
rish -c "wm size"
```

2）find(th=0.8)可指定图片识别率80%相似为找到

3）手机开发者选项开启指针位置功能，可确认shot2(region=None)裁剪范围，region=[x,y,w,h]

4）脚本未适配模板图比例自适应识别，更换不同分辨率手机需要重新截取模板图

5）根据业务添加随机延迟time.sleep(random.uniform(0.3, 0.5))

6) 使用脚本执行python test.py即可
<img width="1200" height="1628" alt="21fe55f32f956e956657a1124d5cc7d6" src="https://github.com/user-attachments/assets/44521775-8a26-4b48-ae58-71c2384bc246" />

