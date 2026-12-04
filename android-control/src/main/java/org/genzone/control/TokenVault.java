package org.genzone.control;

import android.content.Context;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import java.nio.charset.StandardCharsets;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/** No credentials in the APK, backups, logs or browser URLs. */
final class TokenVault {
    private static final String ALIAS="genzone.control.github.v1";
    private final SharedPreferences prefs;
    TokenVault(Context c){prefs=c.getSharedPreferences("private_auth",Context.MODE_PRIVATE);}
    private KeyStore store() throws Exception {
        KeyStore ks=KeyStore.getInstance("AndroidKeyStore");ks.load(null);return ks;
    }
    private SecretKey key() throws Exception {
        KeyStore ks=store();
        if(!ks.containsAlias(ALIAS)){
            KeyGenerator g=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
            g.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256).setRandomizedEncryptionRequired(true).build());
            return g.generateKey();
        }
        return (SecretKey)ks.getKey(ALIAS,null);
    }
    void save(String value) throws Exception {
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding");c.init(Cipher.ENCRYPT_MODE,key());
        byte[] data=c.doFinal(value.getBytes(StandardCharsets.UTF_8));
        if(!prefs.edit().putString("iv",Base64.encodeToString(c.getIV(),Base64.NO_WRAP))
            .putString("cipher",Base64.encodeToString(data,Base64.NO_WRAP)).commit()) throw new IllegalStateException("Salvataggio non riuscito");
    }
    String read(){
        String iv=prefs.getString("iv",null), data=prefs.getString("cipher",null);
        if(iv==null||data==null)return "";
        try {
            Cipher c=Cipher.getInstance("AES/GCM/NoPadding");
            c.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,Base64.decode(iv,Base64.NO_WRAP)));
            return new String(c.doFinal(Base64.decode(data,Base64.NO_WRAP)),StandardCharsets.UTF_8);
        }catch(Exception e){return "";}
    }
    void clear(){
        prefs.edit().clear().commit();
        try{store().deleteEntry(ALIAS);}catch(Exception ignored){}
    }
}
