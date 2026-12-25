# Inserts SVG diagrams in place of [[SVG:name|width_cm|max_height_cm]] markers, removes empty space
# above figures that do not fit on a page, updates the table of contents and fields, saves DOCX and
# exports PDF through Microsoft Word (2019 or later: SVG support).
param(
  [Parameter(Mandatory = $true)][string]$InputDocx,
  [Parameter(Mandatory = $true)][string]$OutputDocx,
  [Parameter(Mandatory = $true)][string]$OutputPdf,
  [Parameter(Mandatory = $true)][string]$SvgDir
)
$ErrorActionPreference = 'Stop'
$cm = 28.3465
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0

# Free space (pt) left on the page before a figure that moved to the next page; -1 if it did not move.
function Get-Gap($fig) {
  $prev = $fig.Previous(1)
  if ($null -eq $prev) { return -1 }
  $prevEnd = $prev.Range.Duplicate
  $prevEnd.MoveEnd(1, -1) | Out-Null
  $prevEnd.Collapse(0)
  if ($fig.Range.Information(3) -eq $prevEnd.Information(3)) { return -1 }
  $setup = $prev.Range.PageSetup
  return ($setup.PageHeight - $setup.BottomMargin) - $prevEnd.Information(6) - 24
}

# Range of the element that follows a figure and may be moved above it: a justified body paragraph
# (text, list item, "where" line) or a borderless one-row formula table. Headings, captions, data
# tables and figures are never moved, so the figure stays within its subsection.
function Get-MovableRange($p) {
  if ($null -eq $p) { return $null }
  $r = $p.Range
  if ($r.Tables.Count -gt 0) {
    $t = $r.Tables.Item(1)
    if ($t.Rows.Count -eq 1 -and $t.Columns.Count -eq 2 -and $t.Borders.Enable -eq 0 -and
        $t.Range.InlineShapes.Count -eq 0) { return $t.Range }
    return $null
  }
  # a paragraph that mentions a figure stays after the previous figure: references keep reading order
  if ($r.Text -match '(?i)рисун') { return $null }
  if ($p.OutlineLevel -eq 10 -and $r.InlineShapes.Count -eq 0 -and $p.Alignment -eq 3 -and
      $p.KeepWithNext -eq 0 -and $r.Text.Trim().Length -gt 1) { return $r }
  return $null
}

function Get-Height($range) {
  $a = $range.Duplicate; $a.Collapse(1)
  $b = $range.Duplicate; $b.MoveEnd(1, -1) | Out-Null; $b.Collapse(0)
  if ($a.Information(3) -eq $b.Information(3)) { return $b.Information(6) - $a.Information(6) + 26 }
  # the range is split across pages: estimate from the number of lines (14 pt, 1.5 line spacing)
  if ($range.Tables.Count -gt 0) { return 10000 }
  return 24.2 * $range.ComputeStatistics(1) + 12
}

# One layout fix: shrink the figure by at most 20 % to fit the gap, or move the next paragraph
# above the figure (the figure still follows its first mention, as GOST 7.32 requires).
function Fix-OneGap($doc) {
  foreach ($shape in $doc.InlineShapes) {
    if ($shape.Range.Information(12) -or $shape.Range.PageSetup.PageWidth -gt 800) { continue }
    $fig = $shape.Range.Paragraphs.Item(1)
    $gap = Get-Gap $fig
    if ($gap -lt 90) { continue }
    $extra = 36 + 24 * $fig.Next(1).Range.ComputeStatistics(1)       # caption and spacing
    $scale = ($gap - $extra) / $shape.Height
    if ($scale -ge 0.8 -and $scale -lt 1 -and $shape.AlternativeText -ne 'shrunk') {   # each figure shrinks once
      $shape.Width = $shape.Width * $scale            # aspect ratio is locked: height follows the width
      $shape.AlternativeText = 'shrunk'
      return 'shrunk'
    }
    $cand = $fig.Next(1).Next(1)
    while ($null -ne $cand -and $cand.Range.Text.Trim().Length -le 1 -and $cand.Range.Tables.Count -eq 0) { $cand = $cand.Next(1) }
    $src = Get-MovableRange $cand
    if ($null -eq $src) { continue }
    # Keep together what reads as one unit: "text ending with a colon" + formula + "where ..." lines
    $unitEnd = $src.End
    $next = $doc.Range($src.End, $src.End).Paragraphs.Item(1)
    if ($src.Text.TrimEnd().EndsWith(':')) {
      $r2 = Get-MovableRange $next
      if ($null -eq $r2) { continue }
      $unitEnd = $r2.End
      $next = $doc.Range($r2.End, $r2.End).Paragraphs.Item(1)
    }
    while ($null -ne $next -and $next.Range.Tables.Count -eq 0 -and $next.FirstLineIndent -lt 1 -and
           $next.Range.Text.Trim().Length -gt 1 -and $next.Alignment -eq 3 -and
           ($next.Range.Text.StartsWith('где ') -or $next.LeftIndent -gt 1)) {
      $unitEnd = $next.Range.End
      $next = $next.Next(1)
    }
    if ((Get-Height ($doc.Range($src.Start, $unitEnd))) -gt $gap) { continue }   # must fit entirely
    if ($shape.Range.PageSetup.Orientation -eq 1) {
      $at = $shape.Range.Sections.Item(1).Range.Start - 1                 # before the section break
    } else {
      $at = $fig.Range.Start
    }
    $src = $src.Duplicate
    $doc.Range($at, $at).FormattedText = $src.FormattedText
    if ($src.Tables.Count -gt 0) { $src.Tables.Item(1).Delete() } else { $src.Delete() | Out-Null }
    return 'moved'
  }
  return $null
}

try {
  # A4-only drivers can corrupt the spacing of text on A3 pages in Word's PDF export.
  # Select an A3-capable driver only in this instance of Word.
  if (Get-Printer -Name 'Microsoft Print to PDF' -ErrorAction SilentlyContinue) {
    $wb = $word.WordBasic
    $wb.GetType().InvokeMember('FilePrintSetup', [Reflection.BindingFlags]::InvokeMethod,
      $null, $wb, @('Microsoft Print to PDF', 1), $null, $null,
      @('Printer', 'DoNotSetAsSysDefault')) | Out-Null
  }
  $doc = $word.Documents.Open($InputDocx, $false, $false)
  $count = 0
  while ($true) {
    $range = $doc.Content
    $find = $range.Find
    $find.ClearFormatting()
    $find.Text = '\[\[SVG:*\]\]'
    $find.MatchWildcards = $true
    if (-not $find.Execute()) { break }
    $parts = $range.Text.Trim('[', ']').Substring(4).Split('|')
    $name = $parts[0]
    $widthPt = [double]::Parse($parts[1], [Globalization.CultureInfo]::InvariantCulture) * $cm
    $maxHeightPt = [double]::Parse($parts[2], [Globalization.CultureInfo]::InvariantCulture) * $cm
    $svg = Join-Path $SvgDir "$name.svg"
    if (-not (Test-Path $svg)) { throw "SVG not found: $svg" }
    $range.Text = ''
    $shape = $doc.InlineShapes.AddPicture($svg, $false, $true, $range)
    $shape.LockAspectRatio = -1
    $ratio = $shape.Height / $shape.Width
    $w = $widthPt
    if ($w * $ratio -gt $maxHeightPt) { $w = $maxHeightPt / $ratio }
    $shape.Width = $w
    $shape.Height = $w * $ratio
    $count++
    Write-Output ("inserted {0}: {1:N1} x {2:N1} cm" -f $name, ($shape.Width / $cm), ($shape.Height / $cm))
  }
  $stats = @{ shrunk = 0; moved = 0 }
  for ($iter = 0; $iter -lt 200; $iter++) {
    $doc.Repaginate()
    $done = Fix-OneGap $doc
    if ($null -eq $done) { break }
    $stats[$done]++
  }
  Write-Output "figures shrunk: $($stats.shrunk); paragraphs moved: $($stats.moved)"
  # built-in TOC 1-3 styles (wdStyleTOC1 = -20): one-and-a-half spacing
  foreach ($id in -20, -21, -22, -23) {
    $st = $doc.Styles.Item($id)
    $st.ParagraphFormat.LineSpacingRule = 1
    $st.ParagraphFormat.SpaceBefore = 0
    $st.ParagraphFormat.SpaceAfter = 0
  }
  $doc.Repaginate()
  foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
  $doc.Fields.Update() | Out-Null
  foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }
  $doc.Repaginate()
  $doc.Fields.Update() | Out-Null
  $doc.SaveAs2($OutputDocx, 16)
  # 17 = PDF, optimize for print, create bookmarks from headings, embed document structure
  $doc.ExportAsFixedFormat($OutputPdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
  Write-Output "pages: $($doc.ComputeStatistics(2)); diagrams: $count"
  $doc.Close(0)
} finally {
  $word.Quit()
  [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
