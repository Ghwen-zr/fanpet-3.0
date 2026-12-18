// Femme Soule · 吧台桌宠 3.0 —— 启动器源码
//
// 编译（在 源码\ 目录里）：
//   C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe -nologo -target:winexe ^
//       -codepage:65001 -win32icon:..\icon.ico -out:..\梵桌宠.exe launcher.cs
//
// 职责只有三件事：
//   1. 在 exe 同级的 源码\ 里确认 fanpet.pyw 存在（找不到就弹窗，别静默退出）；
//   2. 找 pythonw.exe —— 注册表（HKLM/HKCU、64/32 位视图）→ 常见安装目录 → PATH；
//   3. 用 `pythonw.exe -I 源码\fanpet.pyw` 静默拉起桌宠（-I 隔离，避免被当前目录的
//      同名模块劫持；工作目录设成 源码\，和文档里的手动启动方式一致）。
//
// 单实例不在这里做：fanpet.pyw 自己持有 Local\FanPetBar2 互斥体，重复双击会把
// 已有窗口提到前台，不会再开第二只。

using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using Microsoft.Win32;

[assembly: AssemblyTitle("Femme Soule 3.0")]
[assembly: AssemblyDescription("Femme Soule desktop pet launcher")]
[assembly: AssemblyProduct("Femme Soule 3.0")]
[assembly: AssemblyFileVersion("3.0.0.0")]
[assembly: AssemblyVersion("3.0.0.0")]

static class Launcher
{
    const string Title = "Femme Soule";
    const int MB_ICONERROR = 0x00000010;
    const int MB_TOPMOST = 0x00040000;

    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    static extern int MessageBoxW(IntPtr hWnd, string text, string caption, uint type);

    static void Fail(string text, int code)
    {
        MessageBoxW(IntPtr.Zero, text, Title, MB_ICONERROR | MB_TOPMOST);
        Environment.Exit(code);
    }

    [STAThread]
    static void Main()
    {
        string baseDir = AppDomain.CurrentDomain.BaseDirectory.TrimEnd('\\');
        string srcDir = Path.Combine(baseDir, "源码");
        string script = Path.Combine(srcDir, "fanpet.pyw");

        if (!File.Exists(script))
        {
            Fail("找不到程序本体：\r\n" + script + "\r\n\r\n" +
                 "请保持「梵桌宠.exe」和「源码」文件夹在同一目录（别单独把 exe 拷走）。", 2);
        }

        string py = FindPythonw();
        if (py == null)
        {
            Fail("找不到 Python 3。\r\n\r\n" +
                 "请安装 Python 3.10 或更高版本（推荐 3.12），安装时勾选「Add Python to PATH」，" +
                 "然后再双击「梵桌宠.exe」；或者双击同目录的「启动梵桌宠.vbs」兜底启动。", 3);
        }

        try
        {
            var psi = new ProcessStartInfo(py, "-I \"" + script + "\"");
            psi.WorkingDirectory = srcDir;
            psi.UseShellExecute = false;
            psi.CreateNoWindow = true;
            // 把 stdout/stderr 换成新管道：pythonw 不写东西，但绝不能继承调用者
            // （比如从命令行/脚本启动时）的句柄，否则调用方会一直等管道 EOF。
            psi.RedirectStandardOutput = true;
            psi.RedirectStandardError = true;
            Process.Start(psi);
        }
        catch (Exception ex)
        {
            Fail("启动失败：\r\n" + ex.Message, 4);
        }
    }

    static string FindPythonw()
    {
        foreach (string p in Candidates())
        {
            try
            {
                if (!string.IsNullOrEmpty(p) && File.Exists(p))
                    return p;
            }
            catch { /* 非法路径直接跳过 */ }
        }
        return null;
    }

    static IEnumerable<string> Candidates()
    {
        // 1) 注册表：python.org 安装器写的 PythonCore，按版本号从新到旧
        foreach (RegistryHive hive in new[] { RegistryHive.LocalMachine, RegistryHive.CurrentUser })
        {
            foreach (RegistryView view in new[] { RegistryView.Registry64, RegistryView.Registry32 })
            {
                foreach (string p in FromRegistry(hive, view))
                    yield return p;
            }
        }

        // 2) 常见安装目录
        string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        string[] versions = { "314", "313", "312", "311", "310", "39", "38" };
        foreach (string v in versions)
        {
            yield return "C:\\Python" + v + "\\pythonw.exe";
            yield return "C:\\Program Files\\Python" + v + "\\pythonw.exe";
            yield return Path.Combine(local, "Programs", "Python", "Python" + v, "pythonw.exe");
        }

        // 3) PATH
        string path = Environment.GetEnvironmentVariable("PATH") ?? "";
        foreach (string dir in path.Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries))
        {
            string d = dir.Trim().Trim('"');
            if (d.Length == 0 || d.IndexOf("%") >= 0)
                continue;
            yield return Path.Combine(d, "pythonw.exe");
        }
    }

    static IEnumerable<string> FromRegistry(RegistryHive hive, RegistryView view)
    {
        var found = new List<string>();
        try
        {
            using (RegistryKey root = RegistryKey.OpenBaseKey(hive, view))
            using (RegistryKey core = root.OpenSubKey(@"SOFTWARE\Python\PythonCore"))
            {
                if (core == null)
                    return found;
                var versions = new List<string>(core.GetSubKeyNames());
                versions.Sort(StringComparer.OrdinalIgnoreCase);
                versions.Reverse();               // 3.12 排在 3.8 前面
                foreach (string v in versions)
                {
                    using (RegistryKey ip = core.OpenSubKey(v + @"\InstallPath"))
                    {
                        if (ip == null)
                            continue;
                        object win = ip.GetValue("WindowedExecutablePath");
                        string winPath = win as string;
                        if (!string.IsNullOrEmpty(winPath))
                            found.Add(winPath);          // python.org 安装器直接给了 pythonw.exe
                        object exe = ip.GetValue("ExecutablePath");
                        string exePath = exe as string;
                        if (!string.IsNullOrEmpty(exePath))
                        {
                            string w = Path.Combine(Path.GetDirectoryName(exePath), "pythonw.exe");
                            found.Add(w);
                        }
                        object dir = ip.GetValue(null);
                        string dirPath = dir as string;
                        if (!string.IsNullOrEmpty(dirPath))
                            found.Add(Path.Combine(dirPath, "pythonw.exe"));
                    }
                }
            }
        }
        catch { /* 注册表被策略屏蔽时静默落到下一档 */ }
        return found;
    }
}
