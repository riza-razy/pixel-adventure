
[app]

title = Greenwood Chronicles

package.name = pixeladventure
package.domain = org.greenwood

source.dir = .
source.include_exts = py,json,png,mp3
source.exclude_dirs = tests,tools,android,assets/branding,p4a-recipes,__pycache__

version = 0.7.0

icon.filename = %(source.dir)s/assets/branding/greenwood_chronicles_icon.png
presplash.filename = %(source.dir)s/assets/atlas/greenwood_splash_1920x1080.png

requirements = python3==3.11.9,hostpython3==3.11.9,pygame

p4a.local_recipes = %(source.dir)s/p4a-recipes

android.ndk = 28c
p4a.branch = develop
p4a.commit = bb42398b3eb7cf4d8c156b0612d98dd46e76e43b

orientation = landscape
fullscreen = 1

android.archs = arm64-v8a
android.api = 36
android.minapi = 24

android.accept_sdk_license = True

android.extra_manifest_application_arguments = %(source.dir)s/android/application_attributes.xml


[buildozer]

log_level = 2
