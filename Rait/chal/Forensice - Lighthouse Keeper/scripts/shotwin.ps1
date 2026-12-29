# Real screenshot of one window (by title substring) via PrintWindow, even if covered. Usage: shotwin.ps1 <title-substring> <out.png>
param([string]$Title, [string]$Out, [int]$W = 1250, [int]$H = 420)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices; using System.Text;
public class W {
  public delegate bool EnumProc(IntPtr h, IntPtr p);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc f, IntPtr p);
  [DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int cx, int cy, uint f);
  public struct RECT { public int L, T, R, B; }
}
"@
$found = @()
[W]::EnumWindows({ param($h, $p) $sb = New-Object Text.StringBuilder 512; [void][W]::GetWindowText($h, $sb, 512)
  if ([W]::IsWindowVisible($h) -and $sb.ToString() -like "*$Title*") { $script:found += ,@($h, $sb.ToString()) }; $true }, [IntPtr]::Zero) | Out-Null
$found | % { "match: " + $_[1] }
$h = $found[0][0]; if ($W -gt 0) { [void][W]::SetWindowPos($h, [IntPtr]::Zero, 0, 0, $W, $H, 0x16) }; Start-Sleep -Milliseconds 800; $r = New-Object W+RECT; [void][W]::GetWindowRect($h, [ref]$r)
$bmp = New-Object Drawing.Bitmap ($r.R - $r.L), ($r.B - $r.T); $g = [Drawing.Graphics]::FromImage($bmp)
$dc = $g.GetHdc(); [void][W]::PrintWindow($h, $dc, 2); $g.ReleaseHdc($dc)
$bmp.Save($Out, [Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()
