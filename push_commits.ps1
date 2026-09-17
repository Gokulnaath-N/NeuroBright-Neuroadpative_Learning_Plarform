# ==============================================================================
# NeuroBright - Per-File Git Commit & Push Script
# Commits each file individually to build granular commit history & contributions
# ==============================================================================

[CmdletBinding()]
param(
    [string]$RemoteUrl = "https://github.com/Gokulnaath-N/NeuroBright-Neuroadpative_Learning_Plarform.git",
    [string]$Branch = "main",
    [switch]$DryRun
)

$ErrorActionPreference = "Continue"

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host " NeuroBright - Per-File Granular Commit & Push" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Check Git Installation
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "Git is not installed or not found in PATH."
    exit 1
}

# 2. Check Git User Identity
$gitUser = (git config user.name)
$gitEmail = (git config user.email)
Write-Host "`nGit User Identity:" -ForegroundColor Yellow
Write-Host "  Name : $(if ($gitUser) { $gitUser } else { '[NOT SET! Please configure git config --global user.name]' })"
Write-Host "  Email: $(if ($gitEmail) { $gitEmail } else { '[NOT SET! Please configure git config --global user.email]' })"

if (-not $gitEmail) {
    Write-Warning "WARNING: 'user.email' is not set! GitHub will NOT credit contributions to your profile without matching your GitHub account email."
    $response = Read-Host "Do you want to continue anyway? (y/N)"
    if ($response -ne "y" -and $response -ne "Y") {
        Write-Host "Aborted. Configure your email using: git config --global user.email 'your-github-email@example.com'" -ForegroundColor Yellow
        exit 0
    }
}

# 3. Initialize Git if not initialized
if (-not (Test-Path ".git")) {
    Write-Host "`n[1/5] Initializing Git repository..." -ForegroundColor Green
    git init
    git branch -M $Branch
} else {
    Write-Host "`n[1/5] Git repository ready." -ForegroundColor Green
    git branch -M $Branch
}

# 4. Set or Update Remote
Write-Host "`n[2/5] Setting remote repository: $RemoteUrl" -ForegroundColor Green
$remotes = git remote
if ($remotes -contains "origin") {
    git remote set-url origin $RemoteUrl
} else {
    git remote add origin $RemoteUrl
}

# 5. Commit .gitignore first to ensure ignore rules are locked in
Write-Host "`n[3/5] Checking .gitignore..." -ForegroundColor Green
if (-not $DryRun) {
    git add .gitignore
    $gitignoreStatus = (git status --porcelain .gitignore)
    if ($gitignoreStatus) {
        git commit -m "chore: setup comprehensive .gitignore (excludes node_modules, secrets, models, data)"
        Write-Host "  Committed .gitignore" -ForegroundColor DarkGray
    } else {
        Write-Host "  .gitignore is already committed." -ForegroundColor DarkGray
    }
} else {
    Write-Host "  [Dry Run] Would commit .gitignore first" -ForegroundColor DarkGray
}

# 6. Gather all remaining uncommitted files using -uall (recurse into all subdirectories)
Write-Host "`n[4/5] Scanning files to commit individually..." -ForegroundColor Green

$rawStatus = (git status --porcelain -uall)
$filesToCommit = @()

if ($rawStatus) {
    foreach ($line in $rawStatus) {
        if ($line.Length -gt 3) {
            $filePath = $line.Substring(3).Trim('"', ' ')
            # Exclude .gitignore (handled in step 5) and the script itself (handled at the end)
            if ($filePath -and (Test-Path $filePath) -and $filePath -ne ".gitignore" -and $filePath -ne "push_commits.ps1") {
                $filesToCommit += $filePath
            }
        }
    }
}

$totalFiles = $filesToCommit.Count
Write-Host "Found $totalFiles files ready for commit.`n" -ForegroundColor Cyan

if ($totalFiles -eq 0) {
    Write-Host "No new files to commit." -ForegroundColor Yellow
} else {
    $index = 1
    foreach ($file in $filesToCommit) {
        # Craft meaningful commit message based on folder / file type
        $commitMessage = ""
        if ($file -match "\.md$") {
            $commitMessage = "docs: add $file"
        } elseif ($file -match "(package\.json|tsconfig|requirements|\.yaml|\.yml|\.config)") {
            $commitMessage = "config: add $file"
        } elseif ($file -match "(frontend/|src/)") {
            $commitMessage = "feat(frontend): add $file"
        } elseif ($file -match "(ml_service/|train|pipeline|record)") {
            $commitMessage = "feat(ml): add $file"
        } elseif ($file -match "(Backend/|routes/|middleware/)") {
            $commitMessage = "feat(backend): add $file"
        } else {
            $commitMessage = "Add $file"
        }

        if ($DryRun) {
            Write-Host " [DRY RUN $index/$totalFiles] Would commit: $file  ->  `"$commitMessage`"" -ForegroundColor Cyan
        } else {
            Write-Host "[$index/$totalFiles] Adding: $file" -ForegroundColor White
            git add "$file"
            git commit -m "$commitMessage"
            Start-Sleep -Milliseconds 80
        }
        $index++
    }
    
    if ($DryRun) {
        Write-Host "`n[DRY RUN COMPLETE] Total $totalFiles files previewed. Nothing was committed or pushed." -ForegroundColor Yellow
        exit 0
    }
    
    Write-Host "`nAll $totalFiles files successfully committed individually!" -ForegroundColor Green
}

# Also commit this helper script
git add "push_commits.ps1"
if (git status --porcelain "push_commits.ps1") {
    git commit -m "chore: add push_commits automation script"
}

# 7. Push to GitHub
Write-Host "`n[5/5] Pushing commits to GitHub ($RemoteUrl on branch $Branch)..." -ForegroundColor Green
git push -u origin $Branch

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n==========================================================" -ForegroundColor Green
    Write-Host " SUCCESS! All commits have been pushed to GitHub." -ForegroundColor Green
    Write-Host " Repository: $RemoteUrl" -ForegroundColor Green
    Write-Host "==========================================================" -ForegroundColor Green
} else {
    Write-Host "`n==========================================================" -ForegroundColor Red
    Write-Host " PUSH FAILED! Please check the Git error message above." -ForegroundColor Red
    Write-Host "==========================================================" -ForegroundColor Red
    exit 1
}
