# With no arguments this opens a made-up demo world. Pass --root and --home to use your own folders.
if ($args.Count -eq 0) {
    python (Join-Path $PSScriptRoot 'demo.py')
} else {
    python (Join-Path $PSScriptRoot 'serve_dashboard.py') @args
}
