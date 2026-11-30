# search-web.ps1 - web search via DuckDuckGo HTML (no API key), works with 403-blocked
# search providers. Writes results to a UTF-8 JSON file.
# Usage: powershell -File search-web.ps1 -Query "UMG ElevenLabs AI" -Out results.json [-Max 8] [-Proxy socks5h://127.0.0.1:10808]
param(
    [Parameter(Mandatory = $true)][string]$Query,
    [Parameter(Mandatory = $true)][string]$Out,
    [int]$Max = 8,
    [string]$Proxy = '',
    [switch]$EditorialTransport
)

$script:ua = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'

# Research transport only: do not infer success from a file being present.
# The normal commercial caller remains on the existing path below.
if ($EditorialTransport) {
    $payload = [ordered]@{
        schema = 'kg-search-transport/1'
        provider = 'duckduckgo-html'
        query = $Query
        origin = 'NATIVE_TRANSPORT'
        curl_exit = $null
        http_status = $null
        status = 'FAILED'
        html = $null
    }
    $bodyFile = $null
    $errorFile = $null
    try {
        if ([string]::IsNullOrWhiteSpace($Query) -or $Query.Length -gt 1000 -or $Max -lt 1 -or $Max -gt 5) { throw 'Invalid research query bounds' }
        $curl = 'C:\WINDOWS\system32\curl.exe'
        if (-not (Test-Path -LiteralPath $curl -PathType Leaf)) { throw 'Existing curl unavailable' }
        $bodyFile = Join-Path ([System.IO.Path]::GetTempPath()) ('kg_body_' + [guid]::NewGuid().ToString('N') + '.html')
        $errorFile = Join-Path ([System.IO.Path]::GetTempPath()) ('kg_error_' + [guid]::NewGuid().ToString('N') + '.txt')
        $url = 'https://html.duckduckgo.com/html/?q=' + [System.Uri]::EscapeDataString($Query)
        # No shell string assembly, no redirect, no implicit proxy retry.
        # An explicit existing proxy remains available to a caller that is authorized to use it.
        $curlArguments = @('-q', '--silent', '--show-error', '--max-time', '20', '--max-filesize', '524288',
            '--proto', '=https', '--output', $bodyFile, '--write-out', '%{http_code}', '--user-agent', $script:ua)
        if ($Proxy) { $curlArguments += @('--proxy', $Proxy) }
        $curlArguments += @('--', $url)
        $http = & $curl @curlArguments 2> $errorFile
        $exitCode = $LASTEXITCODE
        $payload.curl_exit = $exitCode
        $httpText = (($http | ForEach-Object { [string]$_ }) -join '').Trim()
        if ($httpText -match '^[1-5][0-9]{2}
    $outF = Join-Path $env:TEMP ("curl_out_" + [guid]::NewGuid().ToString('N') + ".txt")
    $errF = Join-Path $env:TEMP ("curl_err_" + [guid]::NewGuid().ToString('N') + ".txt")
    $p = Start-Process -FilePath 'C:\WINDOWS\system32\curl.exe' `
        -ArgumentList $curlArgs `
        -RedirectStandardOutput $outF -RedirectStandardError $errF `
        -WindowStyle Hidden -Wait -PassThru
    Remove-Item $errF -Force -ErrorAction SilentlyContinue
    if (Test-Path $outF) {
        $data = [System.IO.File]::ReadAllText($outF)
        Remove-Item $outF -Force -ErrorAction SilentlyContinue
        return $data
    }
    return ''
}

function Invoke-DdgSearch([string]$qenc, [string]$proxy) {
    $url = 'https://html.duckduckgo.com/html/?q=' + $qenc
    if ($proxy) {
        return Invoke-Curl ("--max-time 20 -s -x `"$proxy`" -A `"$script:ua`" `"$url`"")
    }
    return Invoke-Curl ("--max-time 20 -s -A `"$script:ua`" `"$url`"")
}

function Get-Results([string]$html) {
    $out = @()
    if (-not $html) { return $out }
    $titleMatches = [regex]::Matches($html, '<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', 'Singleline')
    $snippetMatches = [regex]::Matches($html, '<a[^>]*class="result__snippet"[^>]*>(.*?)</a>', 'Singleline')
    for ($i = 0; $i -lt $titleMatches.Count; $i++) {
        $href = [System.Net.WebUtility]::HtmlDecode($titleMatches[$i].Groups[1].Value)
        if ($href -match '^//duckduckgo\.com/l/\?uddg=([^&]+)') {
            $href = [System.Net.WebUtility]::UrlDecode($Matches[1])
        }
        $title = [System.Net.WebUtility]::HtmlDecode($titleMatches[$i].Groups[2].Value)
        $title = [regex]::Replace($title, '<[^>]+>', '')
        $title = ($title -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
        $snippet = ''
        if ($i -lt $snippetMatches.Count) {
            $snippet = [System.Net.WebUtility]::HtmlDecode($snippetMatches[$i].Groups[1].Value)
            $snippet = [regex]::Replace($snippet, '<[^>]+>', ' ')
            $snippet = ($snippet -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
        }
        $t = @{ title = $title; url = $href; snippet = $snippet }
        $out += $t
    }
    return $out
}

$qenc = [System.Uri]::EscapeDataString($Query)
$res = @()
for ($try = 0; $try -lt 2 -and $res.Count -eq 0; $try++) {
    $html = Invoke-DdgSearch $qenc $Proxy
    $res = Get-Results $html
    Start-Sleep -Seconds 3
}
if (-not $Proxy) {
    foreach ($fallback in @('socks5h://127.0.0.1:10808')) {
        if ($res.Count -gt 0) { break }
        $html = Invoke-DdgSearch $qenc $fallback
        $res = Get-Results $html
    }
}
if ($res.Count -gt $Max) { $res = $res | Select-Object -First $Max }
$payload = @{ query = $Query; provider = 'duckduckgo-html'; ts = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); count = $res.Count; results = $res }
$json = $payload | ConvertTo-Json -Depth 4 -Compress
[System.IO.File]::WriteAllText($Out, $json, (New-Object System.Text.UTF8Encoding($false)))
Write-Output ("SEARCH '" + $Query + "' -> " + $res.Count + " results -> " + $Out)) { $payload.http_status = [int]$httpText }
        if ($exitCode -eq 28) { $payload.status = 'TIMED_OUT' }
        elseif ($exitCode -eq 63) { $payload.status = 'INVALID_RESPONSE' }
        elseif ($exitCode -ne 0) { $payload.status = 'FAILED' }
        elseif ($null -eq $payload.http_status) { $payload.status = 'INVALID_RESPONSE' }
        elseif ($payload.http_status -ne 200) { $payload.status = 'HTTP_ERROR' }
        elseif (-not (Test-Path -LiteralPath $bodyFile -PathType Leaf)) { $payload.status = 'INVALID_RESPONSE' }
        else {
            $length = (Get-Item -LiteralPath $bodyFile).Length
            if ($length -lt 1 -or $length -gt 524288) { $payload.status = 'INVALID_RESPONSE' }
            else {
                $strictUtf8 = New-Object System.Text.UTF8Encoding($false, $true)
                try {
                    $payload.html = [System.IO.File]::ReadAllText($bodyFile, $strictUtf8)
                    $payload.status = 'HTTP_OK_UNPARSED'
                } catch { $payload.status = 'INVALID_RESPONSE'; $payload.html = $null }
            }
        }
    } catch {
        $payload.status = 'FAILED'
        $payload.html = $null
    } finally {
        if ($bodyFile) { Remove-Item -LiteralPath $bodyFile -Force -ErrorAction SilentlyContinue }
        if ($errorFile) { Remove-Item -LiteralPath $errorFile -Force -ErrorAction SilentlyContinue }
    }
    # Ephemeral per-query file; no raw provider response is copied to the report.
    $json = $payload | ConvertTo-Json -Depth 4 -Compress
    [System.IO.File]::WriteAllText($Out, $json, (New-Object System.Text.UTF8Encoding($false)))
    exit 0
}

function Invoke-Curl([string]$curlArgs) {
    $outF = Join-Path $env:TEMP ("curl_out_" + [guid]::NewGuid().ToString('N') + ".txt")
    $errF = Join-Path $env:TEMP ("curl_err_" + [guid]::NewGuid().ToString('N') + ".txt")
    $p = Start-Process -FilePath 'C:\WINDOWS\system32\curl.exe' `
        -ArgumentList $curlArgs `
        -RedirectStandardOutput $outF -RedirectStandardError $errF `
        -WindowStyle Hidden -Wait -PassThru
    Remove-Item $errF -Force -ErrorAction SilentlyContinue
    if (Test-Path $outF) {
        $data = [System.IO.File]::ReadAllText($outF)
        Remove-Item $outF -Force -ErrorAction SilentlyContinue
        return $data
    }
    return ''
}

function Invoke-DdgSearch([string]$qenc, [string]$proxy) {
    $url = 'https://html.duckduckgo.com/html/?q=' + $qenc
    if ($proxy) {
        return Invoke-Curl ("--max-time 20 -s -x `"$proxy`" -A `"$script:ua`" `"$url`"")
    }
    return Invoke-Curl ("--max-time 20 -s -A `"$script:ua`" `"$url`"")
}

function Get-Results([string]$html) {
    $out = @()
    if (-not $html) { return $out }
    $titleMatches = [regex]::Matches($html, '<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', 'Singleline')
    $snippetMatches = [regex]::Matches($html, '<a[^>]*class="result__snippet"[^>]*>(.*?)</a>', 'Singleline')
    for ($i = 0; $i -lt $titleMatches.Count; $i++) {
        $href = [System.Net.WebUtility]::HtmlDecode($titleMatches[$i].Groups[1].Value)
        if ($href -match '^//duckduckgo\.com/l/\?uddg=([^&]+)') {
            $href = [System.Net.WebUtility]::UrlDecode($Matches[1])
        }
        $title = [System.Net.WebUtility]::HtmlDecode($titleMatches[$i].Groups[2].Value)
        $title = [regex]::Replace($title, '<[^>]+>', '')
        $title = ($title -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
        $snippet = ''
        if ($i -lt $snippetMatches.Count) {
            $snippet = [System.Net.WebUtility]::HtmlDecode($snippetMatches[$i].Groups[1].Value)
            $snippet = [regex]::Replace($snippet, '<[^>]+>', ' ')
            $snippet = ($snippet -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
        }
        $t = @{ title = $title; url = $href; snippet = $snippet }
        $out += $t
    }
    return $out
}

$qenc = [System.Uri]::EscapeDataString($Query)
$res = @()
for ($try = 0; $try -lt 2 -and $res.Count -eq 0; $try++) {
    $html = Invoke-DdgSearch $qenc $Proxy
    $res = Get-Results $html
    Start-Sleep -Seconds 3
}
if (-not $Proxy) {
    foreach ($fallback in @('socks5h://127.0.0.1:10808')) {
        if ($res.Count -gt 0) { break }
        $html = Invoke-DdgSearch $qenc $fallback
        $res = Get-Results $html
    }
}
if ($res.Count -gt $Max) { $res = $res | Select-Object -First $Max }
$payload = @{ query = $Query; provider = 'duckduckgo-html'; ts = (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'); count = $res.Count; results = $res }
$json = $payload | ConvertTo-Json -Depth 4 -Compress
[System.IO.File]::WriteAllText($Out, $json, (New-Object System.Text.UTF8Encoding($false)))
Write-Output ("SEARCH '" + $Query + "' -> " + $res.Count + " results -> " + $Out)