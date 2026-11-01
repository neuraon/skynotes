@echo off
echo ==============================================
echo Pushing SkyNotes to branch 'web'
echo Repository: https://github.com/neuraon/skynotes.git
echo ==============================================

if not exist .git (
    echo Initializing git repository...
    git init
)

echo Setting up remote origin...
git remote remove origin 2>nul
git remote add origin https://github.com/neuraon/skynotes.git

echo Switching to branch 'web'...
git checkout -B web

echo Staging files (excluding node_modules and dist)...
git add .

echo Committing files...
git commit -m "feat: SkyNotes web app complete and production-ready"

echo Pushing to GitHub (origin web)...
git push -u origin web

echo ==============================================
echo Completed!
echo ==============================================
pause
