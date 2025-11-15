#!/bin/bash
# Safe GitHub push script that preserves existing content

echo "=== GitHub Push Script ==="
echo ""

# Check if there are any changes to commit
if [ -n "$(git status --porcelain)" ]; then
    echo "Staging all changes..."
    git add .
    
    echo -n "Enter commit message (or press Enter for default): "
    read commit_message
    
    if [ -z "$commit_message" ]; then
        commit_message="Update: $(date '+%Y-%m-%d %H:%M:%S')"
    fi
    
    echo "Committing changes..."
    git commit -m "$commit_message"
    
    if [ $? -ne 0 ]; then
        echo "Commit failed. Please check the error above."
        exit 1
    fi
    
    echo "✓ Changes committed successfully!"
    echo ""
else
    echo "No changes to commit. Checking repository status..."
    echo ""
fi

echo "Checking GitHub repository status..."

# Fetch to see if repository exists and has content
if ! git fetch origin 2>/dev/null; then
    echo "Repository not found on GitHub or not accessible."
    echo "Please create the repository at: https://github.com/cyber-joker/CARTP"
    echo "Then run this script again."
    exit 1
fi

# Check if remote has any branches
if git ls-remote --heads origin main >/dev/null 2>&1 || git ls-remote --heads origin master >/dev/null 2>&1; then
    echo "Repository exists and has content on GitHub."
    echo ""
    
    # Fetch all remote content first
    echo "Fetching remote changes..."
    git fetch origin
    
    # Check what branch exists on remote
    remote_branch=""
    if git ls-remote --heads origin main >/dev/null 2>&1; then
        remote_branch="main"
    elif git ls-remote --heads origin master >/dev/null 2>&1; then
        remote_branch="master"
    fi
    
    if [ -n "$remote_branch" ]; then
        # Check if there are differences between local and remote
        current_branch=$(git branch --show-current)
        if [ -z "$current_branch" ]; then
            current_branch="master"
        fi
        
        # Check if local branch is behind remote
        behind=$(git rev-list --count "$current_branch..origin/$remote_branch" 2>/dev/null || echo "0")
        
        if [ "$behind" != "0" ] && [ -n "$behind" ]; then
            echo "⚠ Remote has $behind new commit(s) that you don't have locally."
            echo ""
            echo "Remote changes that will be merged:"
            git log --oneline "$current_branch..origin/$remote_branch" 2>/dev/null
            echo ""
            echo "This will merge remote changes with your local changes."
            echo "No files will be deleted - both sets of changes will be combined."
            echo ""
            echo -n "Continue? (Y/N): "
            read confirm
            
            if [ "$confirm" != "Y" ] && [ "$confirm" != "y" ]; then
                echo "Aborted. No changes were made."
                exit 0
            fi
            
            echo "Merging remote changes..."
            if [ "$remote_branch" = "main" ]; then
                git pull origin main --allow-unrelated-histories --no-edit --no-rebase
            else
                git pull origin master --allow-unrelated-histories --no-edit --no-rebase
                # Rename to main if needed
                current_branch=$(git branch --show-current)
                if [ "$current_branch" = "master" ]; then
                    git branch -M main
                fi
            fi
            
            echo "✓ Merge completed successfully!"
        else
            echo "Local and remote are in sync. No merge needed."
        fi
    fi
    
    echo ""
else
    echo "Repository exists but is empty. Pushing directly..."
fi

# Push to GitHub
echo "Pushing to origin/main..."
if git push -u origin main; then
    echo ""
    echo "✓ Successfully pushed to GitHub!"
    echo "Repository: https://github.com/cyber-joker/CARTP"
else
    echo ""
    echo "✗ Push failed. Please check the error above."
    exit 1
fi

