package org.projectaura.companion;

import java.net.URI;
import java.net.URLDecoder;
import java.util.HashMap;
import java.util.Map;

/** Strict, device-independent parsing of a link supplied directly by Aura on the PC. */
public final class PairingAddress {
    public final String endpoint, pin, code;
    private PairingAddress(String endpoint, String pin, String code) {
        this.endpoint = endpoint; this.pin = pin; this.code = code;
    }

    public static PairingAddress parse(String link) {
        URI uri = URI.create(link.trim());
        if (!"projectaura".equals(uri.getScheme()) || !"pair".equals(uri.getHost())
                || uri.getUserInfo() != null || uri.getFragment() != null || uri.getRawQuery() == null)
            throw new IllegalArgumentException("Use the pairing link from Aura on your PC.");
        Map<String,String> values = new HashMap<>();
        for (String part : uri.getRawQuery().split("&")) {
            String[] pair = part.split("=", 2);
            if (pair.length != 2) throw new IllegalArgumentException("Incomplete pairing link.");
            String key = decode(pair[0]);
            if (values.put(key, decode(pair[1])) != null)
                throw new IllegalArgumentException("Repeated pairing field.");
        }
        String endpoint = values.getOrDefault("endpoint", "");
        String pin = values.getOrDefault("pin", "");
        String code = values.getOrDefault("code", "");
        validateEndpoint(endpoint);
        if (!pin.matches("[a-f0-9]{64}") || !code.matches("[A-Za-z0-9_-]{43}"))
            throw new IllegalArgumentException("Incomplete pairing link.");
        return new PairingAddress(endpoint, pin, code);
    }

    private static String decode(String value) {
        try { return URLDecoder.decode(value, "UTF-8"); }
        catch (java.io.UnsupportedEncodingException impossible) { throw new AssertionError(impossible); }
    }

    public static void validateEndpoint(String value) {
        URI uri = URI.create(value);
        String host = uri.getHost();
        if (!"https".equals(uri.getScheme()) || host == null || uri.getUserInfo() != null
                || uri.getFragment() != null || uri.getQuery() != null || uri.getPort() < 1024
                || uri.getPort() > 65535 || !(uri.getPath().isEmpty() || "/".equals(uri.getPath())))
            throw new IllegalArgumentException("The PC connection must use local HTTPS.");
        String[] parts = host.split("\\.", -1);
        if (parts.length != 4) throw new IllegalArgumentException("Use your PC's local network address.");
        int[] octets = new int[4];
        for (int i=0;i<4;i++) {
            if (!parts[i].matches("0|[1-9][0-9]{0,2}")) throw new IllegalArgumentException("Invalid PC address.");
            octets[i]=Integer.parseInt(parts[i]);
            if (octets[i]>255) throw new IllegalArgumentException("Invalid PC address.");
        }
        boolean local = octets[0]==10 || (octets[0]==172 && octets[1]>=16 && octets[1]<=31)
                || (octets[0]==192 && octets[1]==168) || octets[0]==127;
        if (!local) throw new IllegalArgumentException("The first version connects to a PC on your local network.");
    }
}
