param(
    [string] $Identity = "$HOME\.ssh\devops-vm_ed25519",
    [string] $User = 'efsan'
)
$ErrorActionPreference = 'Stop'
if (!(Test-Path -LiteralPath $Identity)) { throw 'VM1 SSH identity is missing.' }
$ports = @(18080, 8443, 13001)
$listeners = @(Get-NetTCPConnection -State Listen -LocalPort $ports -ErrorAction SilentlyContinue)
if ($listeners.Count) {
    if ($listeners.Count -ne 3 -or ($listeners | Where-Object LocalAddress -ne '127.0.0.1')) {
        throw 'A lab port is in use. Inspect the listeners before opening a new tunnel.'
    }
    $owner = @($listeners.OwningProcess | Sort-Object -Unique)
    if ($owner.Count -ne 1 -or (Get-Process -Id $owner[0]).ProcessName -ne 'ssh') {
        throw 'The requested ports belong to another process.'
    }
} else {
    $options = @('-NT','-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','StrictHostKeyChecking=yes',
        '-o','ExitOnForwardFailure=yes','-o','ServerAliveInterval=20','-o','ServerAliveCountMax=3',
        '-i',('"' + $Identity + '"'),'-p','2222',
        '-L','127.0.0.1:18080:127.0.0.1:8081','-L','127.0.0.1:8443:127.0.0.1:8443',
        '-L','127.0.0.1:13001:127.0.0.1:3001',"$User@127.0.0.1")
    $tunnel = Start-Process -FilePath 'ssh.exe' -ArgumentList $options -WindowStyle Hidden -PassThru
    Start-Sleep -Seconds 3
    if ($tunnel.HasExited) { throw 'SSH tunnel could not start. Verify VM1, port 2222 and the pinned host key.' }
}
$ready = Invoke-RestMethod 'http://127.0.0.1:18080/api/ready' -TimeoutSec 10
if ($ready.status -ne 'ready') { throw 'Demo API is not ready.' }
Write-Output 'SmartBooking demo http://127.0.0.1:18080/'
Write-Output 'Staff portal http://127.0.0.1:18080/admin'
