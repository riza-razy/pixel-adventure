[app]
title = Pixel Adventure
package.name = pixeladventure
package.domain = org.greenwood
source.dir = .
source.include_exts = py,json,png
source.exclude_dirs = tests,tools,android,assets/branding,p4a-recipes,__pycache__
version = 0.5.0
icon.filename = %(source.dir)s/assets/branding/greenwood_chronicles_icon.png
presplash.filename = %(source.dir)s/assets/sprites/presplash.png
# EXPERIMENTAL, not yet proven by a build: see HANDOFF.md
requirements = python3==3.11.9,hostpython3==3.11.9,pygame
p4a.local_recipes = %(source.dir)s/p4a-recipes
android.ndk = 28c
p4a.branch = develop
p4a.commit = bb42398b3eb7cf4d8c156b0612d98dd46e76e43b
orientation = landscape
fullscreen = 1
android.archs = arm64-v8a
android.api = 36
android.minapi = 21
# No permissions are needed. Saves live in app-private storage (ANDROID_PRIVATE).
# Target 36 would otherwise stop sending the Back key to the game.
android.extra_manifest_application_arguments = %(source.dir)s/android/application_attributes.xml

[buildozer]
log_level = 2
