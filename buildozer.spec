[app]
title = Releve
package.name = releve
package.domain = org.releve
source.dir = .
source.include_exts = py
version = 0.1
requirements = python3,kivy==2.3.1,pyjnius,openpyxl,et_xmlfile
orientation = portrait
android.permissions = WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.archs = arm64-v8a
android.accept_sdk_license = True
p4a.branch = develop

[buildozer]
log_level = 2
