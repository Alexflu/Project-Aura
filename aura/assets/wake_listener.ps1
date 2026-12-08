param([int]$ParentPid, [string]$WaveFile = '')
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$recognizer = $null
try {
    Add-Type -AssemblyName System.Speech
    # A CLR callback can report levels while synchronous recognition is running;
    # a PowerShell event action would wait for that recognition call to return.
    Add-Type -ReferencedAssemblies ([System.Speech.Recognition.SpeechRecognitionEngine].Assembly.Location) -TypeDefinition @'
using System;
using System.Diagnostics;
using System.Globalization;
using System.Speech.Recognition;
public static class AuraWakeLevel {
    public static void Attach(SpeechRecognitionEngine recognizer) {
        var clock = Stopwatch.StartNew();
        long last = -100;
        recognizer.AudioLevelUpdated += (sender, args) => {
            long now = clock.ElapsedMilliseconds;
            if (now - last < 100) return;
            last = now;
            Console.WriteLine("LEVEL:" + (args.AudioLevel / 100.0).ToString("0.000", CultureInfo.InvariantCulture));
        };
    }
}
'@
    $info = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() |
        Where-Object { $_.Culture.Name -eq 'en-US' } | Select-Object -First 1
    if ($null -eq $info) { throw 'Install the Windows English (United States) speech recognizer to use local wake phrases.' }
    $recognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine($info)
    $choices = New-Object System.Speech.Recognition.Choices
    $choices.Add([string[]]@('Hey Aura', 'Okay Aura', 'Hello Aura'))
    $builder = New-Object System.Speech.Recognition.GrammarBuilder
    $builder.Culture = $info.Culture
    $builder.Append($choices)
    $recognizer.LoadGrammar((New-Object System.Speech.Recognition.Grammar($builder)))
    if ($WaveFile) { $recognizer.SetInputToWaveFile($WaveFile) }
    else { $recognizer.SetInputToDefaultAudioDevice() }
    [AuraWakeLevel]::Attach($recognizer)
    [Console]::WriteLine('READY')
    while ($true) {
        if ($ParentPid -gt 0 -and -not (Get-Process -Id $ParentPid -ErrorAction SilentlyContinue)) { break }
        $result = $recognizer.Recognize([TimeSpan]::FromSeconds(1))
        if ($null -ne $result -and $result.Confidence -ge 0.65) {
            [Console]::WriteLine('WAKE')
            break
        }
        if ($WaveFile) { break }
    }
} catch {
    [Console]::WriteLine('ERROR:' + $_.Exception.Message.Replace("`r", ' ').Replace("`n", ' '))
    exit 1
} finally {
    if ($null -ne $recognizer) { $recognizer.Dispose() }
}
