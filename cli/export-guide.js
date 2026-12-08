import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

const exec = promisify(execFile);
const guides = {
  chatgpt: {
    url: 'https://chatgpt.com/',
    instructions: '在 ChatGPT 中打开头像 → 设置 → 数据控制 → 导出数据。收到邮件后下载 ZIP，放入项目的 data/00-inbox/chats/，再告诉我导入 ChatGPT 对话。'
  },
  claude: {
    url: 'https://claude.ai/',
    instructions: '在 Claude 网页或桌面版中打开设置 → 隐私 → 导出数据。收到邮件后下载 ZIP，放入项目的 data/00-inbox/chats/，再告诉我导入 Claude 对话。'
  }
};

export function getExportGuide(platform) {
  if (!Object.hasOwn(guides, platform)) throw new Error('暂不支持这个平台的官方导出入口');
  const guide = guides[platform];
  return { platform, ...guide };
}

export async function openExportGuide(platform, { launch = exec } = {}) {
  const guide = getExportGuide(platform);
  const command = process.platform === 'win32' ? 'rundll32.exe' : process.platform === 'darwin' ? 'open' : 'xdg-open';
  const args = process.platform === 'win32' ? ['url.dll,FileProtocolHandler', guide.url] : [guide.url];
  try { await launch(command, args, { windowsHide: true, timeout: 15000 }); return { ...guide, opened: true }; }
  catch { return { ...guide, opened: false }; }
}
