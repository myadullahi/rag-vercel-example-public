#!/bin/bash

# Script to push changes using locally stored GitHub token
# This script reads the token from .env.local and uses it for authentication

# Load the token from .env.local
if [ -f ".env.local" ]; then
    export $(cat .env.local | xargs)
    echo "✅ GitHub token loaded from .env.local"
else
    echo "❌ .env.local file not found"
    exit 1
fi

# Check if token is loaded
if [ -z "$GITHUB_TOKEN" ]; then
    echo "❌ GitHub token not found in .env.local"
    exit 1
fi

# Set the remote URL with token (temporarily)
echo "🔐 Setting up secure remote with token..."
git remote set-url origin https://${GITHUB_TOKEN}@github.com/vkaushik2607/AdCopyGeneratorV1.git

# Push the changes
echo "🚀 Pushing changes to GitHub..."
if [ "$1" = "testing-branch" ]; then
    git push -u origin testing-branch
else
    git push origin main
fi

# Reset remote URL to remove token
echo "🔒 Securing remote URL..."
git remote set-url origin https://github.com/vkaushik2607/AdCopyGeneratorV1.git

echo "✅ Push completed successfully!"
echo "🔒 Token has been removed from remote URL for security"
