#!/usr/bin/env pwsh
# Safe GitHub push script that preserves existing content

Write-Host "=== GitHub Push Script ===" -ForegroundColor Cyan
Write-Host ""

# Check if there are any changes to commit
$status = git status --porcelain
if ($status) {
    Write-Host "Staging all changes..." -ForegroundColor Cyan
    git add .
    
    Write-Host "Enter commit message (or press Enter for default): " -ForegroundColor Yellow -NoNewline
    $commitMessage = Read-Host
    
    if ([string]::IsNullOrWhiteSpace($commitMessage)) {
        $commitMessage = "Update: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    }
    
    Write-Host "Committing changes..." -ForegroundColor Cyan
    git commit -m $commitMessage
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Commit failed. Please check the error above." -ForegroundColor Red
        exit 1
    }
    
    Write-Host "✓ Changes committed successfully!" -ForegroundColor Green
    Write-Host ""
} else {
    Write-Host "No changes to commit. Checking repository status..." -ForegroundColor Yellow
    Write-Host ""
}

Write-Host "Checking GitHub repository status..." -ForegroundColor Cyan

# Fetch to see if repository exists and has content
$fetchResult = git fetch origin 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Repository not found on GitHub or not accessible." -ForegroundColor Yellow
    Write-Host "Please create the repository at: https://github.com/cyber-joker/CARTP" -ForegroundColor Yellow
    Write-Host "Then run this script again." -ForegroundColor Yellow
    exit 1
}

# Check if remote has any branches
$remoteBranches = git branch -r 2>&1
if ($remoteBranches -match "origin/main" -or $remoteBranches -match "origin/master") {
    Write-Host "Repository exists and has content on GitHub." -ForegroundColor Yellow
    Write-Host ""
    
    # Fetch all remote content first
    Write-Host "Fetching remote changes..." -ForegroundColor Cyan
    git fetch origin
    
    # Check what branch exists on remote
    $hasMain = git ls-remote --heads origin main 2>&1
    $hasMaster = git ls-remote --heads origin master 2>&1
    $remoteBranch = $null
    
    if ($hasMain -and -not $hasMain.ToString().Contains("error")) {
        $remoteBranch = "main"
    } elseif ($hasMaster -and -not $hasMaster.ToString().Contains("error")) {
        $remoteBranch = "master"
    }
    
    if ($remoteBranch) {
        # Check if there are differences between local and remote
        $currentBranch = git branch --show-current
        if ($currentBranch -eq "") {
            $currentBranch = "master"
        }
        
        # Check if local branch is behind remote
        $behind = git rev-list --count "$currentBranch..origin/$remoteBranch" 2>&1
        $ahead = git rev-list --count "origin/$remoteBranch..$currentBranch" 2>&1
        
        if ($behind -and $behind -ne "0") {
            Write-Host "⚠ Remote has $behind new commit(s) that you don't have locally." -ForegroundColor Yellow
            Write-Host ""
            Write-Host "Remote changes that will be merged:" -ForegroundColor Cyan
            git log --oneline "$currentBranch..origin/$remoteBranch" 2>&1
            Write-Host ""
            Write-Host "This will merge remote changes with your local changes." -ForegroundColor Yellow
            Write-Host "No files will be deleted - both sets of changes will be combined." -ForegroundColor Green
            Write-Host ""
            Write-Host "Continue? (Y/N): " -ForegroundColor Yellow -NoNewline
            $confirm = Read-Host
            
            if ($confirm -ne "Y" -and $confirm -ne "y") {
                Write-Host "Aborted. No changes were made." -ForegroundColor Red
                exit 0
            }
            
            Write-Host "Merging remote changes..." -ForegroundColor Cyan
            if ($remoteBranch -eq "main") {
                git pull origin main --allow-unrelated-histories --no-edit --no-rebase
            } else {
                git pull origin master --allow-unrelated-histories --no-edit --no-rebase
                # Rename to main if needed
                $currentBranch = git branch --show-current
                if ($currentBranch -eq "master") {
                    git branch -M main
                }
            }
            
            Write-Host "✓ Merge completed successfully!" -ForegroundColor Green
        } else {
            Write-Host "Local and remote are in sync. No merge needed." -ForegroundColor Green
        }
    }
    
    Write-Host ""
} else {
    Write-Host "Repository exists but is empty. Pushing directly..." -ForegroundColor Green
}

# Push to GitHub
Write-Host "Pushing to origin/main..." -ForegroundColor Cyan
git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✓ Successfully pushed to GitHub!" -ForegroundColor Green
    Write-Host "Repository: https://github.com/cyber-joker/CARTP" -ForegroundColor Cyan
} else {
    Write-Host "`n✗ Push failed. Please check the error above." -ForegroundColor Red
    exit 1
}

