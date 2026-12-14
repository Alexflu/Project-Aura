package org.projectaura.companion;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import org.json.JSONObject;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** A revocable Aura-only credential, encrypted with a nonexportable Android key. */
public final class PhoneConnection {
    public final String endpoint, pin, credential, pcName;
    public PhoneConnection(String endpoint, String pin, String credential, String pcName) {
        PairingAddress.validateEndpoint(endpoint);
        if (!pin.matches("[a-f0-9]{64}") || !credential.matches("[a-f0-9]{24}\\.[A-Za-z0-9_-]{43}"))
            throw new IllegalArgumentException("Pair with Aura again.");
        this.endpoint=endpoint; this.pin=pin; this.credential=credential; this.pcName=pcName;
    }

    private static SecretKey key() throws Exception {
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");store.load(null);
        String alias="project-aura-pc";
        if (!store.containsAlias(alias)) {
            KeyGenerator generator=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
            generator.init(new KeyGenParameterSpec.Builder(alias,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
                    .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build());
            generator.generateKey();
        }
        return (SecretKey)store.getKey(alias,null);
    }

    public void save(Context context) throws Exception {
        JSONObject data=new JSONObject().put("endpoint",endpoint).put("pin",pin).put("credential",credential).put("pc_name",pcName);
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");cipher.init(Cipher.ENCRYPT_MODE,key());
        byte[] encrypted=cipher.doFinal(data.toString().getBytes(StandardCharsets.UTF_8));
        context.getSharedPreferences("pc",Context.MODE_PRIVATE).edit()
                .putString("iv",Base64.encodeToString(cipher.getIV(),Base64.NO_WRAP))
                .putString("value",Base64.encodeToString(encrypted,Base64.NO_WRAP)).apply();
    }

    public static PhoneConnection load(Context context) {
        try {
            SharedPreferences prefs=context.getSharedPreferences("pc",Context.MODE_PRIVATE);
            String value=prefs.getString("value",null);if(value==null)return null;
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            cipher.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,Base64.decode(prefs.getString("iv",""),Base64.NO_WRAP)));
            JSONObject data=new JSONObject(new String(cipher.doFinal(Base64.decode(value,Base64.NO_WRAP)),StandardCharsets.UTF_8));
            return new PhoneConnection(data.getString("endpoint"),data.getString("pin"),data.getString("credential"),data.optString("pc_name","your PC"));
        } catch(Exception error) { return null; }
    }

    public static void forget(Context context) { context.getSharedPreferences("pc",Context.MODE_PRIVATE).edit().clear().apply(); }
}
