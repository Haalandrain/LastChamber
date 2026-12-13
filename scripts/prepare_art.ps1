# Fit the source art to the two canvas frames at supported display sizes.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent $PSScriptRoot
$assets = Join-Path $root 'assets'
$destination = Join-Path $assets 'display'
New-Item -ItemType Directory -Path $destination -Force | Out-Null
$source = [System.Drawing.Image]::FromFile((Join-Path $assets 'steel_room.png'))
$sizes = @(0.75, 0.875, 1.0, 1.125, 1.25, 1.5)
$frames = @(
    @{ Name = 'menu'; Width = 1280; Height = 800; Source = @(84, 0, 1504, 940) },
    @{ Name = 'arena'; Width = 772; Height = 353; Source = @(150, 64, 1522, 696) }
)

try {
    foreach ($frame in $frames) {
        foreach ($scale in $sizes) {
            $width = [int][Math]::Round($frame.Width * $scale)
            $height = [int][Math]::Round($frame.Height * $scale)
            $bitmap = [System.Drawing.Bitmap]::new($width, $height, [System.Drawing.Imaging.PixelFormat]::Format24bppRgb)
            $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
            try {
                $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
                $target = [System.Drawing.Rectangle]::new(0, 0, $width, $height)
                $crop = [System.Drawing.Rectangle]::new($frame.Source[0], $frame.Source[1], $frame.Source[2], $frame.Source[3])
                $graphics.DrawImage($source, $target, $crop, [System.Drawing.GraphicsUnit]::Pixel)
                $path = Join-Path $destination ($frame.Name + '-' + $width + '.png')
                $bitmap.Save($path, [System.Drawing.Imaging.ImageFormat]::Png)
            } finally {
                $graphics.Dispose()
                $bitmap.Dispose()
            }
        }
    }
} finally {
    $source.Dispose()
}

$icon = [System.Drawing.Bitmap]::new(64, 64)
$brush = [System.Drawing.Graphics]::FromImage($icon)
$line = [System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml('#e6b675'), 4)
$edge = [System.Drawing.Pen]::new([System.Drawing.ColorTranslator]::FromHtml('#8c6149'), 2)
$memory = [System.IO.MemoryStream]::new()
try {
    $brush.Clear([System.Drawing.ColorTranslator]::FromHtml('#201b17'))
    $brush.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $brush.DrawRectangle($edge, 3, 3, 57, 57)
    foreach ($index in 0..2) {
        $brush.DrawLine($line, 12 + 13 * $index, 45, 25 + 13 * $index, 19)
    }
    $icon.Save($memory, [System.Drawing.Imaging.ImageFormat]::Png)
    $data = $memory.ToArray()
    $file = [IO.File]::Create((Join-Path $assets 'last_chamber.ico'))
    $writer = [IO.BinaryWriter]::new($file)
    try {
        $writer.Write([UInt16]0)
        $writer.Write([UInt16]1)
        $writer.Write([UInt16]1)
        $writer.Write([byte[]]@(64, 64, 0, 0))
        $writer.Write([UInt16]1)
        $writer.Write([UInt16]32)
        $writer.Write([UInt32]$data.Length)
        $writer.Write([UInt32]22)
        $writer.Write($data)
    } finally {
        $writer.Dispose()
    }
} finally {
    $memory.Dispose()
    $line.Dispose()
    $edge.Dispose()
    $brush.Dispose()
    $icon.Dispose()
}
