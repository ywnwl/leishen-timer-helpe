[Uploading README.md…]()
# Leishen Timer Helper

一个 Windows 右下角托盘小工具，用来定时点击雷神加速器右上角的 `暂停时长` 按钮。

## 功能

- 立即暂停
- 30 分钟后暂停
- 1 小时后暂停
- 2 小时后暂停
- 取消定时
- 退出工具时尝试暂停一次
- Windows 注销、重启、关机时尽量尝试暂停一次

关机兜底是尽力而为，因为 Windows 关机时可能很快结束程序。最稳的用法还是提前设置定时暂停。

## 安装依赖

```powershell
python -m pip install -r requirements.txt
```

## 启动

在项目目录运行：

```powershell
$env:PYTHONPATH="src"
python -m leishen_timer.main
```

启动后右下角会出现托盘图标。右键图标选择定时或立即暂停。

## 上传到你自己的 GitHub

先在 GitHub 网站上创建一个空仓库，然后把仓库地址发给我，或者自己运行：

```powershell
git remote add origin <你的仓库地址>
git branch -M main
git push -u origin main
```

如果 Git 要你登录，用 GitHub 账号登录，或使用 GitHub personal access token。

## 测试

```powershell
python -m unittest discover -s tests -v
```

## 手动验证

1. 打开雷神加速器，确认右上角有红色 `暂停时长` 按钮。
2. 启动这个工具。
3. 右键托盘图标，选择 `立即暂停`。
4. 确认雷神加速器收到了暂停点击。
5. 再测试一个定时选项。
