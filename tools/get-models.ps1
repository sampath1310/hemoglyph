# Downloads the PP-OCRv6 tiny models into models/ and checks their SHA-256 values.
# Files that are already correct are not downloaded again.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$root = Join-Path (Split-Path -Parent $PSScriptRoot) 'models'
$files = @(
    @{ Dir = 'tiny_det'; Name = 'inference.onnx'; Repo = 'PP-OCRv6_tiny_det_onnx'; Rev = '2ba1506c0380b8f0b03dd142459aac66d4421f6c'; Sha = '193bab7a04fca699a6c82e6abb5b81bdb28177f0abd4062552b04908dafb19f8' }
    @{ Dir = 'tiny_det'; Name = 'inference.yml';  Repo = 'PP-OCRv6_tiny_det_onnx'; Rev = '2ba1506c0380b8f0b03dd142459aac66d4421f6c'; Sha = '3ac018be6f97499a08faa3bbdeb33640968d9307f6736d152902747a9f259593' }
    @{ Dir = 'tiny_rec'; Name = 'inference.onnx'; Repo = 'PP-OCRv6_tiny_rec_onnx'; Rev = '2612ab37152ae0a677521bae4e1e3d4fb4cf7c30'; Sha = '9ef676d6ed3c88256a2d92c640c44f25b0c40947e111b14b8be8f594091563e6' }
    @{ Dir = 'tiny_rec'; Name = 'inference.yml';  Repo = 'PP-OCRv6_tiny_rec_onnx'; Rev = '2612ab37152ae0a677521bae4e1e3d4fb4cf7c30'; Sha = '66170210bad538e83fff3c4a3867e547d6bf20b50d64b20347c4b913f3034ea1' }
)
foreach ($f in $files) {
    $label = "$($f.Dir)/$($f.Name)"
    $dir = Join-Path $root $f.Dir
    $path = Join-Path $dir $f.Name
    New-Item -ItemType Directory -Force $dir | Out-Null
    if (Test-Path -LiteralPath $path) {
        if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -eq $f.Sha) { "ok          $label"; continue }
        "damaged     $label (downloading again)"
    }
    $part = "$path.part"
    Invoke-WebRequest -UseBasicParsing -Uri "https://huggingface.co/PaddlePaddle/$($f.Repo)/resolve/$($f.Rev)/$($f.Name)" -OutFile $part
    $got = (Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($got -ne $f.Sha) { Remove-Item -LiteralPath $part; throw "${label}: SHA-256 is $got, expected $($f.Sha)" }
    Move-Item -Force -LiteralPath $part -Destination $path
    "downloaded  $label"
}
