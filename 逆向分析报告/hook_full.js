/**
 * Dejian - 完整签名链路 Hook
 * 用法: frida -U -f com.chaozh.iReader.dj -l hook_full.js
 */
Java.perform(function() {
    var PKCS8EncodedKeySpec = Java.use("java.security.spec.PKCS8EncodedKeySpec");
    var Signature = Java.use("java.security.Signature");
    var Base64 = Java.use("android.util.Base64");

    // Hook PKCS8EncodedKeySpec 构造 - 捕获密钥
    PKCS8EncodedKeySpec.$init.overload('[B').implementation = function(keyBytes) {
        var len = keyBytes.length;
        if (len > 500 && len < 2000) {
            var b64 = Base64.encodeToString(keyBytes, 2);
            console.log("\n[KEY] " + len + "B");
            console.log("[KEY_B64] " + b64);
        }
        return this.$init(keyBytes);
    };

    // Hook Signature.update - 捕获被签名的原始数据
    var update = Signature.update.overload('[B');
    update.implementation = function(data) {
        if (data.length > 100) {
            var hex = "";
            for (var i = 0; i < Math.min(data.length, 80); i++) {
                hex += ("0" + (data[i] & 0xFF).toString(16)).slice(-2);
            }
            console.log("\n[SIGN_DATA] len=" + data.length);
            console.log("[SIGN_DATA_HEX] " + hex);
            // Also log as UTF-8 string
            var String = Java.use("java.lang.String");
            var s = String.$new(data, "UTF-8");
            console.log("[SIGN_DATA_STR] " + s);
        }
        return this.update(data);
    };

    // Hook Signature.update(byte[], int, int) overload too
    var update2 = Signature.update.overload('[B', 'int', 'int');
    update2.implementation = function(data, offset, length) {
        if (length > 100) {
            var hex = "";
            for (var i = offset; i < Math.min(offset + length, offset + 80); i++) {
                hex += ("0" + (data[i] & 0xFF).toString(16)).slice(-2);
            }
            console.log("\n[SIGN_DATA2] len=" + length + " offset=" + offset);
            console.log("[SIGN_DATA2_HEX] " + hex);
        }
        return this.update(data, offset, length);
    };

    console.log("[*] Hooks installed: PKCS8EncodedKeySpec, Signature.update");
    console.log("[*] Trigger API call to see SIGN_DATA and KEY");
});
