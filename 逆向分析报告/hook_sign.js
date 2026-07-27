/**
 * Dejian API 签名参数 Hook 脚本
 * 目标: com.chaozh.iReader.dj
 * 
 * 使用方法:
 *   1. 确保 Frida server 在设备上运行
 *   2. 启动 App
 *   3. frida -U -l hook_sign.js com.chaozh.iReader.dj
 *   4. 在 App 中触发任意网络请求
 *   5. 查看控制台输出获取签名原文、签名结果、Sec 值等
 */

Java.perform(function() {
    console.log("[*] Dejian Sign Hook Script Loaded");
    console.log("[*] Trigger any API request in the app to capture data");
    console.log("");

    // ============================================================
    // 1. Hook HttpInit.getSignHeaders - 捕获签名原文
    // ============================================================
    try {
        var HttpInit = Java.use("com.zhangyue.app.init.http.HttpInit");
        HttpInit.getSignHeaders.implementation = function(path, queryParams, postBody) {
            console.log("[HttpInit.getSignHeaders] CALLED");
            console.log("  path: " + path);
            console.log("  postBody: " + postBody);
            
            // 打印 queryParams
            if (queryParams != null) {
                var keys = queryParams.keySet().toArray();
                console.log("  queryParams (" + keys.length + " items):");
                for (var i = 0; i < keys.length; i++) {
                    console.log("    " + keys[i] + " = " + queryParams.get(keys[i]));
                }
            }
            
            // 调用原方法
            var result = this.getSignHeaders(path, queryParams, postBody);
            
            // 打印返回的签名 headers
            var resultKeys = result.keySet().toArray();
            console.log("  SIGN HEADERS:");
            for (var i = 0; i < resultKeys.length; i++) {
                console.log("    " + resultKeys[i] + ": " + result.get(resultKeys[i]));
            }
            
            // 打印完整签名原文（用于验证 Python 实现）
            var timestamp = result.get("X-SIG-Timestamp");
            var paramsStr = "";
            if (queryParams != null) {
                var keys = queryParams.keySet().toArray();
                for (var i = 0; i < keys.length; i++) {
                    if (i > 0) paramsStr += "&";
                    paramsStr += keys[i] + "=" + queryParams.get(keys[i]);
                }
            }
            var origin = "" + "&" + paramsStr + "&" + path + "&" + timestamp;
            console.log("  ORIGIN STRING:");
            console.log("  >>>" + origin + "<<<");
            console.log("  ORIGIN LENGTH: " + origin.length);
            console.log("");
            
            return result;
        };
        console.log("[+] Hooked HttpInit.getSignHeaders");
    } catch(e) {
        console.log("[-] HttpInit hook failed: " + e);
    }

    // ============================================================
    // 2. Hook JNISecurity.d - 捕获 sr() 调用参数
    // ============================================================
    try {
        var JNISecurity = Java.use("com.zhangyue.security.JNISecurity");
        
        JNISecurity.d.overload('boolean', '[B', 'long', 'java.util.Map').implementation = function(z10, data, timestamp, map) {
            console.log("[JNISecurity.d] CALLED (sr signing)");
            console.log("  z10 (isProduction): " + z10);
            console.log("  timestamp: " + timestamp);
            console.log("  data length: " + data.length);
            
            // 打印 data (origin bytes) 的 hex
            var dataStr = "";
            for (var i = 0; i < Math.min(data.length, 200); i++) {
                dataStr += String.fromCharCode(data[i]);
            }
            console.log("  origin (first 200 chars): " + dataStr);
            
            // 调用原方法
            var result = this.d(z10, data, timestamp, map);
            
            console.log("  SIGN RESULT:");
            if (map != null) {
                console.log("    Ver: " + map.get("X-SIG-Ver"));
                console.log("    Sec: " + map.get("X-SIG-Sec"));
            }
            
            // 转 base64
            var Base64 = Java.use("android.util.Base64");
            console.log("    Sign: " + Base64.encodeToString(result, 2));
            console.log("");
            
            return result;
        };
        console.log("[+] Hooked JNISecurity.d");
    } catch(e) {
        console.log("[-] JNISecurity.d hook failed: " + e);
    }

    // ============================================================
    // 3. Hook JNISecurity.c - 捕获旧签名 (signRsaSha256)
    // ============================================================
    try {
        var JNISecurity = Java.use("com.zhangyue.security.JNISecurity");
        
        JNISecurity.c.overload('com.zhangyue.security.JNISecurity$EDITION', '[B').implementation = function(edition, data) {
            console.log("[JNISecurity.c] CALLED (hash signing)");
            console.log("  edition: " + edition);
            
            var dataStr = "";
            for (var i = 0; i < Math.min(data.length, 200); i++) {
                dataStr += String.fromCharCode(data[i]);
            }
            console.log("  origin: " + dataStr);
            
            var result = this.c(edition, data);
            
            var Base64 = Java.use("android.util.Base64");
            console.log("  Sign: " + Base64.encodeToString(result, 2));
            console.log("");
            
            return result;
        };
        console.log("[+] Hooked JNISecurity.c");
    } catch(e) {
        console.log("[-] JNISecurity.c hook failed: " + e);
    }

    // ============================================================
    // 4. Hook Device.getDeviceId / getAndroidId - 验证参数值
    // ============================================================
    try {
        var Device = Java.use("com.zhangyue.app.provider.device.Device");
        
        Device.getDeviceId.overload('boolean').implementation = function(plaintext) {
            var result = this.getDeviceId(plaintext);
            console.log("[Device.getDeviceId] plaintext=" + plaintext + " result=" + result);
            return result;
        };
        console.log("[+] Hooked Device.getDeviceId");
    } catch(e) {
        console.log("[-] Device hook failed: " + e);
    }

    // ============================================================
    // 5. Hook UtilsKt.convertMapToParams - 查看参数拼接
    // ============================================================
    try {
        var UtilsKt = Java.use("com.zhangyue.app.net.UtilsKt");
        var Map = Java.use("java.util.Map");
        
        UtilsKt.convertMapToParams.overload('java.util.Map', 'boolean', 'boolean').implementation = function(params, sort, encode) {
            var result = this.convertMapToParams(params, sort, encode);
            console.log("[UtilsKt.convertMapToParams] sort=" + sort + " encode=" + encode);
            console.log("  result (first 200): " + (result != null ? result.substring(0, 200) : "null"));
            return result;
        };
        console.log("[+] Hooked UtilsKt.convertMapToParams");
    } catch(e) {
        console.log("[-] UtilsKt hook failed: " + e);
    }

    console.log("[*] All hooks installed. Now trigger API requests in the app...");
    console.log("[*] Navigate to the bookstore/shortplay tab to trigger the nav/v2 API");
});
