import Foundation

/// 小白验证 · 全能方案兼容版本（无视壳子）—— iOS 侧接入参数
/// 全部取自 加密器 / 卡密包内 assets/xb_config.json 的「软件配置」栏
enum AppConfig {

    // MARK: - 授权参数（黑马竞价 softId 4504）

    /// 软件识别码
    static let soft = "rJLE5YxCBWrvw0oM6s"
    /// 软件秘钥，用于请求与响应签名
    static let secretKey = "BxG8KoMnzcQfvodYbiUCksufL2p72EW7"
    /// RC4 秘钥，请求/响应正文的流密钥
    static let rc4Key = "v3ydPSjPllW3nXliZP3i1Z7TlUnJ8DEyApqczHwOi2ZV5G9v"
    /// 客户端签名算法模板，[data] 与 [key] 为占位
    static let signTemplate = "123[data]456[key]789"
    /// 服务端签名算法模板（校验响应用）
    static let serverSignTemplate = "123[data]456[key]789"

    /// 软件版本，需与后台一致（xb_config.appVersion = 1.0）
    static let version = "1.0"
    /// 软件特征码：服务端只校验「非空」，取值由 soft 派生（md5(soft) 大写），
    /// 与王中王的特征码区分开，避免两个软件共用同一特征值
    static let feature = "70685DE52951B891FC54A64DADA3B7A1"

    // MARK: - 线路

    static let endpoints = [
        "https://api2.xbzhan.com/api",
        "https://api3.xbzhan.com/api",
        "https://api4.xbzhan.com/api",
        "https://api1.xiaobaizhan.com/api",
        "https://api2.xiaobaizhan.com/api",
        "https://api3.xiaobaizhan.com/api"
    ]

    // MARK: - 运行参数

    /// 心跳周期（秒），后台默认 180
    static let heartbeatInterval: TimeInterval = 180
    /// 单次请求超时
    static let requestTimeout: TimeInterval = 15
    /// 自动登录：本地凭证有效时跳过卡密输入
    static let autoLogin = true

    // MARK: - 主程序

    /// 预置卡密：填了就首启自动验证（客户不用手输，也不会卡在验证页）；
    /// 留空则只回填上次输入过的卡密，需要客户手动点「立即验证」
    static let presetCard = ""
    /// 预置卡密的配套密码（卡密本身无密码就留空）
    static let presetPassword = ""

    /// 验证通过后加载的主页面（bundle 内 www/index.html）
    static let mainEntry = "index.html"
    /// 应用显示名（与 Info.plist CFBundleDisplayName 一致）
    static let appTitle = "黑马竞价"
    static let killOnHeartbeatFail = true
}
