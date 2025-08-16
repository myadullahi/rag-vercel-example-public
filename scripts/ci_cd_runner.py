#!/usr/bin/env python3
"""
CI/CD Pipeline Runner for AI Ad Copy Generator
Python-based automation script for testing and deployment workflow
"""

import os
import sys
import subprocess
import time
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# Configuration
MAIN_BRANCH = "main"
TESTING_BRANCH = "testing-branch"
REMOTE = "origin"

# Colors for output
class Colors:
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'  # No Color

def print_status(message: str):
    """Print status message with blue color"""
    print(f"{Colors.BLUE}[INFO]{Colors.NC} {message}")

def print_success(message: str):
    """Print success message with green color"""
    print(f"{Colors.GREEN}[SUCCESS]{Colors.NC} {message}")

def print_warning(message: str):
    """Print warning message with yellow color"""
    print(f"{Colors.YELLOW}[WARNING]{Colors.NC} {message}")

def print_error(message: str):
    """Print error message with red color"""
    print(f"{Colors.RED}[ERROR]{Colors.NC} {message}")

def run_command(command: List[str], timeout: int = 300, capture_output: bool = True) -> Tuple[bool, str, str]:
    """Run a shell command with timeout and return results"""
    try:
        print_status(f"Running: {' '.join(command)}")
        result = subprocess.run(
            command,
            capture_output=capture_output,
            text=True,
            timeout=timeout
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        print_error(f"Command timed out after {timeout}s")
        return False, "", "Command timed out"
    except Exception as e:
        print_error(f"Command failed with exception: {e}")
        return False, "", str(e)

def run_git_with_token(command: List[str], timeout: int = 300) -> Tuple[bool, str, str]:
    """Run git commands with PAT authentication"""
    try:
        # Load token from .env.local
        if not os.path.exists(".env.local"):
            print_error(".env.local file not found. Please create it with GITHUB_TOKEN=your_token")
            return False, "", ".env.local file not found"
        
        # Read token
        with open(".env.local", "r") as f:
            env_content = f.read()
        
        token = None
        for line in env_content.split('\n'):
            if line.startswith('GITHUB_TOKEN='):
                token = line.split('=', 1)[1].strip()
                break
        
        if not token:
            print_error("GITHUB_TOKEN not found in .env.local")
            return False, "", "GITHUB_TOKEN not found"
        
        # Set remote with token temporarily
        remote_url = f"https://{token}@github.com/vkaushik2607/AdCopyGeneratorV1.git"
        success, stdout, stderr = run_command(['git', 'remote', 'set-url', 'origin', remote_url], timeout=timeout)
        if not success:
            return False, stdout, stderr
        
        # Run the git command
        success, stdout, stderr = run_command(command, timeout=timeout)
        
        # Reset remote URL for security
        run_command(['git', 'remote', 'set-url', 'origin', 'https://github.com/vkaushik2607/AdCopyGeneratorV1.git'], timeout=timeout)
        
        return success, stdout, stderr
        
    except Exception as e:
        print_error(f"Git with token failed: {e}")
        return False, "", str(e)

def check_git_repo() -> bool:
    """Check if we're in a git repository"""
    try:
        result = subprocess.run(['git', 'rev-parse', '--git-dir'], 
                              capture_output=True, text=True)
        return result.returncode == 0
    except:
        return False

def get_current_branch() -> str:
    """Get current git branch"""
    try:
        result = subprocess.run(['git', 'branch', '--show-current'], 
                              capture_output=True, text=True)
        return result.stdout.strip()
    except:
        return "unknown"

def create_testing_branch() -> bool:
    """Create testing branch from main"""
    print_status(f"Creating testing branch: {TESTING_BRANCH}")
    
    # Check if testing branch already exists
    success, stdout, stderr = run_command(['git', 'show-ref', '--verify', '--quiet', f'refs/heads/{TESTING_BRANCH}'])
    
    if success:
        print_warning("Testing branch already exists. Switching to it...")
        success, stdout, stderr = run_command(['git', 'checkout', TESTING_BRANCH])
        if not success:
            print_error(f"Failed to checkout testing branch: {stderr}")
            return False
        
        success, stdout, stderr = run_git_with_token(['git', 'pull', REMOTE, TESTING_BRANCH])
        if not success:
            print_warning(f"Failed to pull testing branch: {stderr}")
    else:
        # Create new testing branch from main
        success, stdout, stderr = run_command(['git', 'checkout', MAIN_BRANCH])
        if not success:
            print_error(f"Failed to checkout main branch: {stderr}")
            return False
        
        success, stdout, stderr = run_command(['git', 'pull', REMOTE, MAIN_BRANCH])
        if not success:
            print_warning(f"Failed to pull main branch: {stderr}")
        
        success, stdout, stderr = run_command(['git', 'checkout', '-b', TESTING_BRANCH])
        if not success:
            print_error(f"Failed to create testing branch: {stderr}")
            return False
        
        print_success(f"Created testing branch: {TESTING_BRANCH}")
    
    return True

def install_dependencies() -> bool:
    """Install Python dependencies"""
    print_status("Installing dependencies...")
    
    if not Path("requirements.txt").exists():
        print_warning("requirements.txt not found, skipping dependency installation")
        return True
    
    # Install main requirements
    success, stdout, stderr = run_command([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
    if not success:
        print_error(f"Failed to install requirements: {stderr}")
        return False
    
    # Install test dependencies
    test_deps = ['pytest', 'pytest-asyncio', 'requests']
    for dep in test_deps:
        success, stdout, stderr = run_command([sys.executable, '-m', 'pip', 'install', dep])
        if not success:
            print_warning(f"Failed to install {dep}: {stderr}")
    
    return True

def run_test_suite() -> bool:
    """Run the complete test suite"""
    print_status("Running comprehensive test suite...")
    
    # Check if tests directory exists
    if not Path("tests").exists():
        print_error("Tests directory not found. Please ensure you're in the project root.")
        return False
    
    # Install dependencies
    if not install_dependencies():
        return False
    
    # Define test files with their timeouts
    test_files = [
        ("test_ci_cd_simple.py", [], 300)
    ]
    
    passed = 0
    total = len(test_files)
    
    for test_file, args, timeout in test_files:
        test_path = Path("tests") / test_file
        
        if not test_path.exists():
            print_warning(f"Test file not found: {test_file}")
            continue
        
        print_status(f"🧪 Running {test_file}...")
        
        command = ["python3", str(test_path)] + args
        success, stdout, stderr = run_command(command, timeout=timeout)
        
        if success:
            print_success(f"{test_file} passed!")
            passed += 1
        else:
            print_error(f"{test_file} failed!")
            if stderr:
                print(f"Error: {stderr}")
            return False
    
    print_success(f"🎉 {passed}/{total} tests passed successfully!")
    return True

def check_github_actions_status() -> bool:
    """Check if GitHub Actions are passing for the current branch"""
    print_status("Checking GitHub Actions status...")
    
    # Get current branch
    current_branch = get_current_branch()
    print_status(f"Current branch: {current_branch}")
    
    # For testing-branch, we need to check if CI/CD passed
    if current_branch == TESTING_BRANCH:
        print_status("🔍 Checking GitHub Actions status automatically...")
        
        # Check if we have the required tools
        try:
            import requests
            import json
        except ImportError:
            print_error("requests library not found. Install with: pip3 install requests")
            print_status("Falling back to manual confirmation...")
            return check_github_actions_manual()
        
        # Load GitHub token
        if not os.path.exists(".env.local"):
            print_error(".env.local file not found. Please create it with GITHUB_TOKEN=your_token")
            return False
        
        with open(".env.local", "r") as f:
            env_content = f.read()
        
        token = None
        for line in env_content.split('\n'):
            if line.startswith('GITHUB_TOKEN='):
                token = line.split('=', 1)[1].strip()
                break
        
        if not token:
            print_error("GITHUB_TOKEN not found in .env.local")
            return False
        
        # Check GitHub Actions status
        return check_github_actions_api(token)
    
    return True

def check_github_actions_manual() -> bool:
    """Manual confirmation fallback"""
    print_status("⚠️  IMPORTANT: Before merging to main, ensure GitHub Actions pass!")
    print_status("  1. Push your changes to testing-branch")
    print_status("  2. Check GitHub Actions: https://github.com/vkaushik2607/AdCopyGeneratorV1/actions")
    print_status("  3. Wait for all tests to pass (green checkmark)")
    print_status("  4. Then run: python3 scripts/ci_cd_runner.py merge-to-main")
    
    response = input("\n❓ Have GitHub Actions passed for testing-branch? (y/N): ").strip().lower()
    if response not in ['y', 'yes']:
        print_warning("Please wait for GitHub Actions to pass before merging to main")
        return False
    
    print_success("GitHub Actions check confirmed!")
    return True

def check_github_actions_api(token: str) -> bool:
    """Check GitHub Actions status via API"""
    import requests
    import time
    
    headers = {
        'Authorization': f'token {token}',
        'Accept': 'application/vnd.github.v3+json'
    }
    
    # GitHub Actions API endpoint
    api_url = "https://api.github.com/repos/vkaushik2607/AdCopyGeneratorV1/actions/runs"
    
    print_status("🔍 Polling GitHub Actions status...")
    
    max_attempts = 30  # 5 minutes with 10-second intervals
    attempt = 0
    
    while attempt < max_attempts:
        try:
            response = requests.get(api_url, headers=headers, timeout=10)
            if response.status_code == 200:
                runs = response.json().get('workflow_runs', [])
                
                # Find the latest run for testing-branch
                testing_runs = [run for run in runs if run.get('head_branch') == 'testing-branch']
                if testing_runs:
                    latest_run = testing_runs[0]
                    status = latest_run.get('status')
                    conclusion = latest_run.get('conclusion')
                    
                    print_status(f"Latest run: {latest_run.get('id')} - Status: {status} - Conclusion: {conclusion}")
                    
                    if status == 'completed':
                        if conclusion == 'success':
                            print_success("✅ GitHub Actions completed successfully!")
                            return True
                        elif conclusion == 'failure':
                            print_error("❌ GitHub Actions failed! Please fix issues before merging.")
                            return False
                        elif conclusion == 'cancelled':
                            print_warning("⚠️ GitHub Actions were cancelled. Please check manually.")
                            return False
                    
                    # Still running
                    if status == 'in_progress':
                        print_status(f"⏳ GitHub Actions still running... (attempt {attempt + 1}/{max_attempts})")
                    elif status == 'queued':
                        print_status(f"⏳ GitHub Actions queued... (attempt {attempt + 1}/{max_attempts})")
                    elif status == 'waiting':
                        print_status(f"⏳ GitHub Actions waiting... (attempt {attempt + 1}/{max_attempts})")
                else:
                    print_status("⏳ No recent runs found for testing-branch... (attempt {attempt + 1}/{max_attempts})")
            
            else:
                print_warning(f"GitHub API returned status {response.status_code}")
        
        except Exception as e:
            print_warning(f"API check failed: {e}")
        
        attempt += 1
        if attempt < max_attempts:
            print_status("⏳ Waiting 10 seconds before next check...")
            time.sleep(10)
    
    print_warning("⏰ Timeout reached. Please check GitHub Actions manually:")
    print_status("📊 Check: https://github.com/vkaushik2607/AdCopyGeneratorV1/actions")
    
    # Fallback to manual confirmation
    return check_github_actions_manual()

def merge_to_main() -> bool:
    """Merge testing branch to main for Railway deployment"""
    print_status("Merging testing branch to main for Railway deployment...")
    
    # Check GitHub Actions status first
    if not check_github_actions_status():
        return False
    
    # Switch to main branch
    success, stdout, stderr = run_command(['git', 'checkout', MAIN_BRANCH])
    if not success:
        print_error(f"Failed to checkout main branch: {stderr}")
        return False
    
    # Pull latest changes
    success, stdout, stderr = run_git_with_token(['git', 'pull', REMOTE, MAIN_BRANCH])
    if not success:
        print_warning(f"Failed to pull main branch: {stderr}")
    
    # Merge testing branch
    merge_message = f"Merge testing-branch: All tests passed, ready for Railway deployment"
    success, stdout, stderr = run_command(['git', 'merge', TESTING_BRANCH, '--no-ff', '-m', merge_message])
    
    if not success:
        print_error(f"Failed to merge testing branch to main: {stderr}")
        return False
    
    print_success("Successfully merged testing branch to main!")
    
    # Push to trigger Railway deployment
    print_status("Pushing to main to trigger Railway deployment...")
    success, stdout, stderr = run_git_with_token(['git', 'push', REMOTE, MAIN_BRANCH])
    
    if not success:
        print_error(f"Failed to push to main branch: {stderr}")
        return False
    
    print_success("🎉 Successfully pushed to main! Railway will deploy automatically (already configured).")
    print_status("Check GitHub Actions for test results: https://github.com/[your-repo]/actions")
    return True

def show_status():
    """Show current git status and branch information"""
    print_status("Git Repository Status:")
    print("=" * 50)
    
    current_branch = get_current_branch()
    print(f"Current branch: {current_branch}")
    
    print("\nRemote branches:")
    success, stdout, stderr = run_command(['git', 'branch', '-r'])
    if success:
        print(stdout)
    
    print("\nRecent commits:")
    success, stdout, stderr = run_command(['git', 'log', '--oneline', '-5'])
    if success:
        print(stdout)
    
    print("\nWorking directory status:")
    success, stdout, stderr = run_command(['git', 'status', '--short'])
    if success:
        print(stdout)

def push_to_testing_branch() -> bool:
    """Push current changes to testing-branch to trigger GitHub Actions"""
    print_status("Pushing to testing-branch to trigger GitHub Actions...")
    
    # Check if we're on testing branch, if not, switch to it
    current_branch = get_current_branch()
    if current_branch != TESTING_BRANCH:
        print_status(f"Currently on {current_branch}. Switching to {TESTING_BRANCH}...")
        
        # Check if testing branch exists
        success, stdout, stderr = run_command(['git', 'show-ref', '--verify', '--quiet', f'refs/heads/{TESTING_BRANCH}'])
        if not success:
            print_error(f"Testing branch {TESTING_BRANCH} does not exist. Please create it first with 'create-testing'")
            return False
        
        # Switch to testing branch
        success, stdout, stderr = run_command(['git', 'checkout', TESTING_BRANCH])
        if not success:
            print_error(f"Failed to switch to {TESTING_BRANCH}: {stderr}")
            return False
        
        print_success(f"✅ Switched to {TESTING_BRANCH}")
        
        # Pull latest changes
        success, stdout, stderr = run_git_with_token(['git', 'pull', REMOTE, TESTING_BRANCH])
        if not success:
            print_warning(f"Failed to pull latest changes: {stderr}")
    
    # Add and commit changes
    success, stdout, stderr = run_command(['git', 'add', '.'])
    if not success:
        print_error(f"Failed to add changes: {stderr}")
        return False
    
    # Quick check if there are changes to commit (optimized)
    success, stdout, stderr = run_command(['git', 'diff', '--cached', '--name-only'], timeout=10)
    if not success:
        # Fallback to status check
        success, stdout, stderr = run_command(['git', 'status', '--porcelain'], timeout=10)
    
    if not success or not stdout.strip():
        print_warning("No changes to commit")
        return True
    
    # Commit changes with user input for meaningful commit messages
    print_status("💬 Enter a commit message (or press Enter for automatic timestamp):")
    user_message = input("Commit message: ").strip()
    
    if user_message:
        commit_message = user_message
    else:
        commit_message = f"Update {TESTING_BRANCH}: {time.strftime('%Y-%m-%d %H:%M:%S')}"
        print_status(f"Using automatic message: {commit_message}")
    
    success, stdout, stderr = run_command(['git', 'commit', '-m', commit_message])
    if not success:
        print_error(f"Failed to commit changes: {stderr}")
        return False
    
    # Push to testing-branch
    success, stdout, stderr = run_git_with_token(['git', 'push', REMOTE, TESTING_BRANCH])
    if not success:
        print_error(f"Failed to push to testing-branch: {stderr}")
        return False
    
    print_success("✅ Successfully pushed to testing-branch!")
    print_status("🔍 GitHub Actions will now run automatically")
    print_status("📊 Check progress: https://github.com/vkaushik2607/AdCopyGeneratorV1/actions")
    print_status("⏳ Wait for all tests to pass (green checkmark) before merging to main")
    
    return True

def run_app_locally() -> bool:
    """Start the FastAPI application locally for development and testing"""
    print_status("🚀 Starting FastAPI application locally...")
    
    # Check if uvicorn is available
    try:
        import uvicorn
    except ImportError:
        print_error("uvicorn not found. Installing...")
        success, stdout, stderr = run_command(['pip3', 'install', 'uvicorn'], timeout=60)
        if not success:
            print_error("Failed to install uvicorn")
            return False
    
    # Check if the app directory exists
    if not os.path.exists("app/main.py"):
        print_error("app/main.py not found. Please run this from the project root.")
        return False
    
    # Kill any existing process on port 8000
    print_status("🔍 Checking for existing processes on port 8000...")
    
    # Find processes using port 8000
    success, stdout, stderr = run_command(['lsof', '-ti:8000'], timeout=10)
    if success and stdout.strip():
        pids = stdout.strip().split('\n')
        print_status(f"Found {len(pids)} process(es) using port 8000. Terminating...")
        
        for pid in pids:
            if pid.strip():
                print_status(f"Killing process {pid}...")
                run_command(['kill', '-9', pid.strip()], timeout=10)
        
        # Wait a moment for processes to terminate
        import time
        time.sleep(2)
        print_success("✅ Port 8000 cleared successfully!")
    
    print_status("✅ Starting server on http://localhost:8000")
    print_status("📱 Frontend: http://localhost:8000/frontend/modern-index.html")
    print_status("🔧 API Docs: http://localhost:8000/docs")
    print_status("⏹️  Press Ctrl+C to stop the server")
    print_status("")
    
    try:
        # Start the FastAPI server using subprocess to avoid module path issues
        print_status("🚀 Starting server with uvicorn...")
        success, stdout, stderr = run_command(['python3', '-m', 'uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000', '--reload'], timeout=None, capture_output=False)
        
        if not success:
            print_error(f"Server failed to start: {stderr}")
            return False
        
        return True
    except KeyboardInterrupt:
        print_status("🛑 Server stopped by user")
        return True
    except Exception as e:
        print_error(f"Failed to start server: {e}")
        return False

def show_help():
    """Show help message"""
    print("🚀 CI/CD Pipeline Runner for AI Ad Copy Generator")
    print("=" * 60)
    print()
    print("Usage: python3 ci_cd_runner.py [OPTION]")
    print()
    print("Options:")
    print("  create-testing    Create testing branch and switch to it")
    print("  push-testing      Push changes to testing-branch (with custom commit message)")
    print("  check-ci          Check GitHub Actions status for testing-branch")
    print("  run-app           Start FastAPI application locally for development")
    print("  run-tests         Run the complete test suite locally")
    print("  merge-to-main     Merge testing branch to main (triggers Railway deployment)")
    print("  full-pipeline     Run complete pipeline: create testing → run tests → merge to main")
    print("  status            Show current git status and branch information")
    print("  help              Show this help message")
    print()
    print("Examples:")
    print("  python3 ci_cd_runner.py create-testing    # Create and switch to testing branch")
    print("  python3 ci_cd_runner.py run-tests         # Run all tests")
    print("  python3 ci_cd_runner.py full-pipeline     # Complete automated pipeline")
    print()
    print("💡 Pro Tip: Use 'push-testing' to trigger GitHub Actions, then 'merge-to-main' after they pass!")
    print()

def main():
    """Main execution function"""
    print_status("🚀 Main CI/CD Pipeline Runner for AI Ad Copy Generator")
    print("=" * 70)
    
    # Check if we're in a git repository
    if not check_git_repo():
        print_error("Not in a git repository. Please run this script from your project root.")
        sys.exit(1)
    
    # Parse command line arguments
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1]
    
    try:
        if command == "create-testing":
            if create_testing_branch():
                print_success("Testing branch setup complete!")
            else:
                print_error("Failed to setup testing branch")
                sys.exit(1)
        
        elif command == "push-testing":
            if push_to_testing_branch():
                print_success("Successfully pushed to testing-branch!")
            else:
                print_error("Failed to push to testing-branch")
                sys.exit(1)
        
        elif command == "check-ci":
            if check_github_actions_status():
                print_success("GitHub Actions check completed!")
            else:
                print_error("GitHub Actions check failed")
                sys.exit(1)
        
        elif command == "run-app":
            if run_app_locally():
                print_success("Application started successfully!")
            else:
                print_error("Failed to start application")
                sys.exit(1)
        
        elif command == "run-tests":
            if run_test_suite():
                print_success("All tests passed! Ready for production merge.")
            else:
                print_error("Tests failed. Please fix issues before merging to main.")
                sys.exit(1)
        
        elif command == "merge-to-main":
            if merge_to_main():
                print_success("Successfully merged and deployed!")
            else:
                print_error("Failed to merge to main")
                sys.exit(1)
        
        elif command == "full-pipeline":
            print_status("Running complete CI/CD pipeline...")
            if create_testing_branch() and run_test_suite():
                print_success("Tests passed! Proceeding to merge...")
                if merge_to_main():
                    print_success("🎉 Complete pipeline successful!")
                else:
                    print_error("Pipeline failed at merge stage")
                    sys.exit(1)
            else:
                print_error("Pipeline failed at testing stage. Aborting merge.")
                sys.exit(1)
        
        elif command == "status":
            show_status()
        
        elif command == "help":
            show_help()
        
        else:
            print_error(f"Unknown command: {command}")
            show_help()
            sys.exit(1)
    
    except KeyboardInterrupt:
        print("\n⚠️ Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
