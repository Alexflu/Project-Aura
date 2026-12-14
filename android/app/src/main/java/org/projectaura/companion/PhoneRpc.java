package org.projectaura.companion;

import org.json.JSONObject;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.security.cert.CertificateException;
import java.security.cert.X509Certificate;
import javax.net.ssl.HttpsURLConnection;
import javax.net.ssl.SSLContext;
import javax.net.ssl.TrustManager;
import javax.net.ssl.X509TrustManager;

/** HTTPS verified against the exact certificate in the trusted, one-time PC link. */
public final class PhoneRpc {
    private final String endpoint, credential;
    private final SSLContext tls;

    public PhoneRpc(String endpoint, String pin, String credential) throws Exception {
        PairingAddress.validateEndpoint(endpoint);
        if (!pin.matches("[a-f0-9]{64}")) throw new IllegalArgumentException("Invalid PC fingerprint.");
        this.endpoint=endpoint.endsWith("/")?endpoint.substring(0,endpoint.length()-1):endpoint;
        this.credential=credential;
        byte[] expected=new byte[32];
        for(int i=0;i<32;i++)expected[i]=(byte)Integer.parseInt(pin.substring(i*2,i*2+2),16);
        TrustManager trust=new X509TrustManager() {
            @Override public void checkClientTrusted(X509Certificate[] chain,String auth) throws CertificateException {
                throw new CertificateException("Client certificates are not used.");
            }
            @Override public void checkServerTrusted(X509Certificate[] chain,String auth) throws CertificateException {
                try {
                    if(chain==null||chain.length==0)throw new CertificateException("No PC certificate.");
                    chain[0].checkValidity();
                    if(!MessageDigest.isEqual(expected,MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded())))
                        throw new CertificateException("The PC certificate changed. Pair with Aura again.");
                } catch(CertificateException error){throw error;}
                catch(Exception error){throw new CertificateException(error);}
            }
            @Override public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
        };
        tls=SSLContext.getInstance("TLS");tls.init(null,new TrustManager[]{trust},new SecureRandom());
    }

    public JSONObject post(String path,JSONObject value) throws Exception {
        if(!path.matches("/v1/(pair|unpair|calls/(prepare|start|status|stop))"))throw new IllegalArgumentException("Unknown phone operation.");
        HttpsURLConnection request=(HttpsURLConnection)new URL(endpoint+path).openConnection();
        request.setSSLSocketFactory(tls.getSocketFactory());
        // Keep the platform hostname check; the generated PC certificate includes its LAN IP.
        request.setInstanceFollowRedirects(false);
        request.setConnectTimeout(5000);request.setReadTimeout(path.endsWith("/start")?65000:5000);
        request.setRequestMethod("POST");request.setRequestProperty("Content-Type","application/json");
        if(credential!=null)request.setRequestProperty("Authorization","Bearer "+credential);
        byte[] payload=value.toString().getBytes(StandardCharsets.UTF_8);
        request.setDoOutput(true);request.setFixedLengthStreamingMode(payload.length);
        try {
            try(java.io.OutputStream stream=request.getOutputStream()){stream.write(payload);}
            int status=request.getResponseCode();
            InputStream stream=status>=200&&status<300?request.getInputStream():request.getErrorStream();
            if(stream==null)throw new java.io.IOException("Aura's PC connection did not respond.");
            ByteArrayOutputStream data=new ByteArrayOutputStream();
            try(InputStream body=stream){
                byte[] buffer=new byte[4096];int count;
                while((count=body.read(buffer))!=-1){
                    if(data.size()+count>131072)throw new java.io.IOException("The PC response was too large.");
                    data.write(buffer,0,count);
                }
            }
            JSONObject result=new JSONObject(data.toString("UTF-8"));
            if(status<200||status>=300)throw new java.io.IOException(result.optString("error","The PC could not connect this call."));
            return result;
        } finally { request.disconnect(); }
    }
}
