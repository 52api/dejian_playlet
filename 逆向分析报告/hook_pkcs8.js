/**
 * Dejian (得间小说) PKCS8EncodedKeySpec Hook
 * 用法: frida -U -f com.chaozh.iReader.dj -l hook_pkcs8.js --no-pause
 * 
 * 功能:
 *   1. Hook PKCS8EncodedKeySpec 构造函数，捕获完整的 RSA 私钥 DER 字节
 *   2. 自动保存到 /sdcard/dejian_key_*.bin
 *   3. 输出 Base64 编码的密钥到控制台
 */

Java.perform(function() {
    var PKCS8EncodedKeySpec = Java.use("java.security.spec.PKCS8EncodedKeySpec");
    
    // Hook 构造函数 PKCS8EncodedKeySpec(byte[])
    PKCS8EncodedKeySpec.$init.overload('[B').implementation = function(keyBytes) {
        var len = keyBytes.length;
        console.log("\n[!!!] PKCS8EncodedKeySpec captured: " + len + " bytes");
        
        // 只关心小于 2000 字节的（RSA 密钥通常 ~1190-1216 字节）
        if (len > 500 && len < 2000) {
            // 转为 Base64
            var Base64 = Java.use("android.util.Base64");
            var b64 = Base64.encodeToString(keyBytes, 2); // NO_WRAP
            
            console.log("[!!!] KEY_B64=" + b64);
            
            // 保存到文件
            try {
                var ts = Date.now();
                var path = "/sdcard/dejian_key_" + len + "B_" + ts + ".bin";
                var FileOutputStream = Java.use("java.io.FileOutputStream");
                var fos = FileOutputStream.$new(path);
                fos.write(keyBytes);
                fos.close();
                console.log("[!!!] Saved to: " + path);
            } catch(e) {
                console.log("[!!!] Save failed: " + e);
            }
        }
        
        // 调用原始构造函数
        return this.$init(keyBytes);
    };
    
    console.log("[*] PKCS8EncodedKeySpec hook installed");
    console.log("[*] Waiting for API calls to trigger signing...");
    console.log("[*] After capture, pull files: adb pull /sdcard/dejian_key_*.bin");
});
