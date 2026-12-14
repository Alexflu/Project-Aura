package org.projectaura.companion;

import java.net.URLEncoder;

public final class PairingAddressTest {
    private static void check(boolean value){if(!value)throw new AssertionError();}
    private static String link(String endpoint)throws Exception{
        return "projectaura://pair?endpoint="+URLEncoder.encode(endpoint,"UTF-8")+"&pin="+"a".repeat(64)+"&code="+"b".repeat(43);
    }
    public static void main(String[] args)throws Exception{
        check(PairingAddress.parse(link("https://192.168.1.4:27985")).endpoint.equals("https://192.168.1.4:27985"));
        check(PairingAddress.parse(link("https://10.0.0.9:27985")).pin.length()==64);
        for(String endpoint:new String[]{"http://10.0.0.1:27985","https://example.com:27985","https://8.8.8.8:27985",
                "https://10.0.0.1:27985/path","https://user@10.0.0.1:27985","https://10.0.0.1:27985?x=1",
                "https://10.0.0.1:27985#data","https://10.0.0.1:443","https://010.0.0.1:27985"}){
            try{PairingAddress.parse(link(endpoint));throw new AssertionError(endpoint);}catch(IllegalArgumentException expected){}
        }
        try{PairingAddress.parse(link("https://10.0.0.1:27985")+"&pin="+"c".repeat(64));throw new AssertionError();}
        catch(IllegalArgumentException expected){}
        System.out.println("PairingAddress: local HTTPS, fingerprint and duplicate-field checks passed");
    }
}
