/** 用户本地偏好 —— 麦克风同意、转述显示等。 */
const KEY = "iris_user_prefs";

export type UserPrefs = {
  /** 在说/听时显示听到的与说出的文本（转述） */
  showTranscript: boolean;
  /** 转述时附加中文对照（需联网翻译） */
  showTranslation: boolean;
  /** 用户已阅读并同意麦克风使用说明 */
  micConsented: boolean;
  /** 浏览器已成功授权麦克风（getUserMedia 通过） */
  micBrowserGranted: boolean;
};

const DEFAULTS: UserPrefs = {
  showTranscript: true,
  showTranslation: false,
  micConsented: false,
  micBrowserGranted: false,
};

export function loadUserPrefs(): UserPrefs {
  if (typeof window === "undefined") return { ...DEFAULTS };
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return { ...DEFAULTS };
    return { ...DEFAULTS, ...JSON.parse(raw) };
  } catch {
    return { ...DEFAULTS };
  }
}

export function saveUserPrefs(patch: Partial<UserPrefs>): UserPrefs {
  const next = { ...loadUserPrefs(), ...patch };
  if (typeof window !== "undefined") {
    localStorage.setItem(KEY, JSON.stringify(next));
  }
  return next;
}

export const MIC_PRIVACY_TEXT =
  "Iris 仅在您点击麦克风按钮时访问麦克风，用于口语练习与发音评分。" +
  "录音仅用于实时转写与评分，默认不上传长期存储；您可随时在浏览器设置中撤销权限。";
