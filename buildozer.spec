[app]
title = Попугай-Лётчик
package.name = parrotgame
package.domain = org.parrot
source.dir = .
source.include_exts = py,png,jpg,json
version = 1.0
requirements = hostpython3==3.11.15,python3==3.11.15,cython==0.29.34,pygame==2.6.1
orientation = landscape
fullscreen = 1
android.api = 33
android.minapi = 21
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
