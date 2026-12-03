set -e
python maps.py > maps-output.txt 2>&1
"C:/Users/futur/tools/blender-5.2.1/blender.exe" -b -t 2 --factory-startup --python-exit-code 1 -P author.py > author-output.txt 2>&1
python build.py >build-output.txt 2>&1
"C:/Users/futur/tools/blender-5.2.1/blender.exe" -b -t 2 --factory-startup --python-exit-code 1 -P verify_source.py >source-output.txt 2>&1
"C:/Users/futur/tools/blender-5.2.1/blender.exe" -b -t 2 --factory-startup --python-exit-code 1 -P verify_parity.py >parity-output.txt 2>&1
"C:/Users/futur/tools/blender-5.2.1/blender.exe" -b -t 2 --factory-startup --python-exit-code 1 -P verify_theme.py >theme-output.txt 2>&1
node.exe --test --test-reporter=tap tests.mjs >motion-output.txt 2>&1
python verify_browser.py >browser-output.txt 2>&1
python verify_extended.py >extended-output.txt 2>&1
python comparison.py && python package_source.py >package-output.txt 2>&1
