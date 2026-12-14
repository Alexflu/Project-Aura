package org.projectaura.companion;

public final class WakeGateTest {
    private static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
    public static void main(String[] args) {
        WakeGate gate = new WakeGate();
        check(!gate.accept("the phone is over here", 1, 100), "Ordinary speech must not wake Aura");
        check(!gate.accept("hey aura", .2, 100), "Low-confidence hypotheses must not wake Aura");
        check(!gate.accept("hey aura [unk]", 1, 100), "Unknown words must not count as the phrase");
        check(gate.accept(" HEY   AURA ", .9, 100), "A normalized, confident phrase should wake Aura");
        check(!gate.accept("hey aura", 1, 1000), "Repeated decoder output must not repeat the reply");
        check(gate.accept("okay aura", 1, 7000), "The listener should rearm after cooldown");
        gate.setEnabled(false);
        check(!gate.accept("hello aura", 1, 15000), "Stop must suppress a late recognition result");
        gate.setEnabled(true);
        check(!gate.accept("hey aura", Double.NaN, 15000), "Invalid confidence must not trigger");
        check(gate.accept("hello aura", 1, 15000), "A valid new wake should work after enabling");
        check(WakeGate.inputLevel(new byte[100], 100) == 0, "Silence must not show microphone activity");
        byte[] loud = new byte[100];
        for (int i = 0; i < loud.length; i += 2) { loud[i] = (byte)255; loud[i + 1] = 127; }
        check(WakeGate.inputLevel(loud, loud.length) > .99, "The input indicator must measure PCM input");
        System.out.println("PASS: wake phrases, confidence, deduplication, cooldown, stop, invalid input and measured microphone level.");
    }
}
