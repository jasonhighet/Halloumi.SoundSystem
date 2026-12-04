# Paths: this script lives in tools/ozone-measure/fits; the recordings in measurements/ at the repo root.
# The Bass.Net registration is read from Halloumi.Shuffler beside this repo, never copied into a file.
$root = Resolve-Path "$PSScriptRoot\..\..\.."
$s = "$root\measurements"
$t = "$PSScriptRoot\..\run.py"
$reg = (Select-String -Path "$root\..\Halloumi.Shuffler\Halloumi.BassEngine\Helpers\AudioEngineHelper.cs" -Pattern 'Registration\("([^"]+)", "([^"]+)"\)').Matches[0]
$env:BASSNET_REG = $reg.Groups[1].Value + "|" + $reg.Groups[2].Value
$clean = @("out_gain=-18", "room_dry=0.5")
$runs = @(
    @(@("q_bass", "only=bass") + $clean),
    @(@("q_lim", "only=lim") + $clean),
    @(@("q_sat", "only=sat") + $clean),
    @(@("q_widen", "only=widen") + $clean),
    @("q_room", "only=room", "out_gain=-18"),
    @("q_default", "out_gain=-18")
)
foreach ($r in $runs) { py -I $t "$s\work" "$s\in" "$s\out" @r }
"batch2 done"
