cd ~/code/folding-cube-82mm
cp /mnt/c/Users/james/stage_render.py render.py; cp /mnt/c/Users/james/stage_README.md README.md
timeout 600 xvfb-run -a -s "-screen 0 1600x1200x24" .venv/bin/python -u render.py 2>&1 | tail -1
rm -f stage_* probe.sh setup.sh get_slicer*.sh slice_*.sh gstat.sh trial.sh run_*.sh pr_test.py pr_setup.sh sections.py sections2.py measure.py measure2.py analyze_original.py foldcheck.py probe_mf.py
mkdir -p research && for f in analyze_original measure measure2 foldcheck; do cp /mnt/c/Users/james/stage_$f.py research/$f.py 2>/dev/null; done
printf '.venv/\nbuild/\nsliced/\noriginal/unz/\n__pycache__/\n*.stl\n' > .gitignore
[ -d .git ] || git init -q -b main
git add -A && git -c user.name="James Huckle" -c user.email="$(git config --global user.email)" commit -q -m "Modular 82 mm marker cube: six separate panels with 45-degree T-keys

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" && git log --oneline -1
git status --short | head
