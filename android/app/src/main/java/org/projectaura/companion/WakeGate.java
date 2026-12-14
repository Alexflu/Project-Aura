package org.projectaura.companion;

import java.util.Locale;
import java.util.Set;

/** Final-result gate shared by the listener and ordinary JVM tests. */
public final class WakeGate {
    private static final Set<String> PHRASES = Set.of("hey aura", "okay aura", "hello aura");
    private long lastWake = Long.MIN_VALUE;
    private volatile boolean enabled = true;

    public boolean accept(String finalText, double confidence, long elapsedMs) {
        String normalized = finalText == null ? "" : finalText.trim().toLowerCase(Locale.ROOT).replaceAll("\\s+", " ");
        if (!enabled || !Double.isFinite(confidence) || confidence < .68 || confidence > 1
                || elapsedMs < 0 || !PHRASES.contains(normalized)) return false;
        if (lastWake != Long.MIN_VALUE && elapsedMs - lastWake < 6500) return false;
        lastWake = elapsedMs;
        return true;
    }

    public void setEnabled(boolean value) { enabled = value; }

    public static float inputLevel(byte[] pcm, int length) {
        if (length < 2) return 0;
        double energy = 0;
        for (int i = 0; i + 1 < length; i += 2) {
            short sample = (short)((pcm[i] & 255) | (pcm[i + 1] << 8));
            energy += (double) sample * sample;
        }
        return (float)Math.min(1, Math.sqrt(energy / (length / 2)) / 32768.0);
    }
}
