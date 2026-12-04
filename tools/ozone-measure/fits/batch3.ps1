# Paths: this script lives in tools/ozone-measure/fits; the recordings in measurements/ at the repo root.
# The Bass.Net registration is read from Halloumi.Shuffler beside this repo, never copied into a file.
$root = Resolve-Path "$PSScriptRoot\..\..\.."
$s = "$root\measurements"
$t = "$PSScriptRoot\..\run.py"
$reg = (Select-String -Path "$root\..\Halloumi.Shuffler\Halloumi.BassEngine\Helpers\AudioEngineHelper.cs" -Pattern 'Registration\("([^"]+)", "([^"]+)"\)').Matches[0]
$env:BASSNET_REG = $reg.Groups[1].Value + "|" + $reg.Groups[2].Value
$clean = @("out_gain=-18", "room_dry=0.5")
$sweeps = @("--only", "sweep_L_24,sweep_R_24,sweep_L_40,sweep_R_40")
$tones = @("--only", "tones,step_80,step_1000,step_5000")
$runs = @(
    # EQ shape away from the band edges
    @(@("e_mid", "only=eq", "eq_g1=0", "eq_g4=0", "eq_f2=1000", "eq_g2=6", "eq_q2=1", "eq_f3=5000", "eq_g3=-9", "eq_q3=0.3") + $clean + $sweeps),
    @(@("e_low", "only=eq", "eq_f1=60", "eq_g1=8", "eq_q1=2", "eq_g2=0", "eq_g3=0", "eq_g4=0") + $clean + $sweeps),
    # do the all-off dips follow the cutoffs?
    @(@("n_bc500", "only=none", "bass_cutoff=500") + $clean + $sweeps),
    @(@("n_sc8000", "only=none", "sat_cutoff=8000") + $clean + $sweeps),
    @(@("n_wc1000", "only=none", "widen_cutoff=1000") + $clean + $sweeps),
    # widening shape
    @(@("w_c1000", "only=widen", "widen_cutoff=1000") + $clean + $sweeps),
    @(@("w_neg", "only=widen", "widen=-0.68") + $clean + $sweeps),
    # saturation controls
    @(@("s_amt3", "only=sat", "sat_amount=3") + $clean + $tones),
    @(@("s_amt12", "only=sat", "sat_amount=12") + $clean + $tones),
    @(@("s_c1000", "only=sat", "sat_cutoff=1000") + $clean + $tones),
    @(@("s_mix50", "only=sat", "sat_mix=50") + $clean + $tones),
    # bass compressor controls
    @(@("b_r2", "only=bass", "bass_ratio=2") + $clean + $tones),
    @(@("b_t25", "only=bass", "bass_threshold=-25", "bass_gain=0") + $clean + $tones),
    @(@("b_c400", "only=bass", "bass_cutoff=400") + $clean + $tones),
    # limiter controls
    @(@("l_rel100", "only=lim", "lim_release=100") + $clean + $tones),
    @(@("l_unk100", "only=lim", "lim_unknown=100") + $clean + $tones),
    @(@("l_t9", "only=lim", "lim_threshold=-9", "lim_margin=0") + $clean + $tones)
)
foreach ($r in $runs) { py -I $t "$s\work" "$s\in" "$s\out" @r }
"batch3 done"
