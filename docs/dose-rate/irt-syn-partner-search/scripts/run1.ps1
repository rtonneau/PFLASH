param($n)
$env:PATH="<HDF5 bin>;$env:G4_ROOT\bin;$env:PATH"  # set <HDF5 bin> for your machine
$w=$PSScriptRoot; $sw=[Diagnostics.Stopwatch]::StartNew()
& "$w\..\..\examples\dose-rate-study\build-stock\history.exe" --config "$w\cfg\$n.cfg" --output "$w\out\$n" *> "$w\out-$n.log"
"$n exit $LASTEXITCODE $([int]$sw.Elapsed.TotalSeconds) s"
