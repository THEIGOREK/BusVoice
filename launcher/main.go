// BusVoice — портативный запуск: находит рядом с собой папку python\ и busvoice.py,
// запускает pythonw.exe без окна консоли. Ничего не качает, ничего не пишет в реестр —
// КРОМЕ случая, когда чего-то из необходимого на ПК реально не хватает (см. ensurePrereqs
// ниже): тогда — и только тогда — launcher один раз докачивает официальный установщик,
// ставит его тихо (без окон мастера установки) и сам удаляет скачанный файл.
//
// Поводом стала жалоба пользователя: на чистом ПК без Python/Java/Visual C++ Runtime
// двойной клик по BusVoice.exe раньше просто ничего не делал (os.Stat(python\pythonw.exe)
// не находил папку — и функция main тихо завершалась, return, без единого окна или строки
// в лог). Теперь: 1) если есть своя папка python\ — используем её, как и раньше; 2) если
// её нет, ищем pythonw.exe в PATH (вдруг Python уже стоит в системе); 3) если и так не
// нашли — пробуем сами поставить недостающее (Python, Visual C++ Runtime, Java) и повторить
// поиск; 4) если и после этого ничего не нашли — показываем ОДНО окно с понятной ошибкой
// (раньше тут было полное молчание).
package main

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"syscall"
	"time"
	"unsafe"
)

// ---------------------------------------------------------------------------------------
// Константы: прямые, версионные ссылки на официальные тихие установщики. Пользователь дал
// страницы-визитки (java.com/ru/download, python.org/downloads) — это НЕ прямые файлы, их
// нельзя просто скачать одним GET-запросом (там редиректы/JS/выбор ОС вручную), поэтому
// берём официальные прямые ссылки С ТЕХ ЖЕ сайтов на конкретный установщик под Windows x64,
// который умеет молча ставиться (/quiet). Ссылку на Visual C++ пользователь прислал на
// Яндекс.Диск (это не исполняемый файл "на лету" — обычная публичная ссылка на диск, файл
// скачивается через официальное публичное API Яндекс.Диска, см. vcRedistPublicURL ниже).
const (
	pythonInstallerURL = "https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe"
	vcRedistPublicURL  = "https://disk.yandex.ru/d/iNi30WMSw20tWg"
	// Java: java.com/ru/download — это страница с ручным выбором, не прямой файл. Берём
	// официальный скриптуемый эндпоинт Eclipse Adoptium (тот же OpenJDK, которым пользуется
	// половина автоустановщиков в мире) — он отдаёт готовый .msi под Windows x64 без
	// страницы-визитки и без лицензионного клик-through, который невозможно пройти без
	// присутствия человека за ПК.
	javaInstallerURL = "https://api.adoptium.net/v3/binary/latest/17/ga/windows/x64/jre/hotspot/normal/eclipse?project=jdk"
)

func main() {
	exe, err := os.Executable()
	if err != nil {
		return
	}
	dir := filepath.Dir(exe)
	logPath := filepath.Join(dir, "data", "launcher_log.txt")

	logf := func(format string, a ...interface{}) {
		msg := time.Now().Format("15:04:05 ") + fmt.Sprintf(format, a...) + "\r\n"
		_ = os.MkdirAll(filepath.Join(dir, "data"), 0o755)
		f, e := os.OpenFile(logPath, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o644)
		if e == nil {
			_, _ = f.WriteString(msg)
			_ = f.Close()
		}
	}

	py := findPython(dir)
	if py == "" {
		logf("pythonw.exe не найден (ни в своей папке, ни в PATH) — проверяю и ставлю недостающее")
		ensurePrereqs(dir, logf)
		py = findPython(dir)
	}

	// Visual C++ Runtime и Java нужны не самому запуску (его делает только Python), а части
	// функций программы внутри (аудио-библиотеки, сторонние инструменты) — ставим их тоже на
	// первом запуске, чтобы потом в процессе работы не вылезала ошибка на ровном месте, даже
	// если Python уже как-то нашёлся сам.
	if py != "" {
		ensureVCRedist(logf)
		ensureJava(logf)
	}

	if py == "" {
		logf("Python так и не найден после попытки установки — показываю окно с ошибкой")
		showError("BusVoice: не найден Python",
			"Не удалось найти или установить Python — BusVoice не может запуститься.\n\n"+
				"Подробности: "+logPath+"\n\n"+
				"Попробуйте установить Python вручную с https://www.python.org/downloads/\n"+
				"(обязательно поставьте галочку \"Add python.exe to PATH\") и запустите BusVoice ещё раз.")
		return
	}

	script := filepath.Join(dir, "busvoice.py")
	cmd := exec.Command(py, script)
	cmd.Dir = dir
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: 0x00000008} // DETACHED_PROCESS
	if err := cmd.Start(); err != nil {
		logf("не удалось запустить %s %s: %v", py, script, err)
	}
}

// findPython: сперва своя портативная папка рядом с exe (как и раньше — приоритет, ничего
// не трогаем в системе, если она уже есть), иначе — pythonw.exe откуда-нибудь из PATH
// (например, пользователь уже ставил Python сам, но без нашей папки python\).
func findPython(dir string) string {
	own := filepath.Join(dir, "python", "pythonw.exe")
	if _, err := os.Stat(own); err == nil {
		return own
	}
	if p, err := exec.LookPath("pythonw.exe"); err == nil {
		return p
	}
	if p, err := exec.LookPath("pythonw"); err == nil {
		return p
	}
	return ""
}

// ---------------------------------------------------------------------------------------
// Установка недостающего. Каждая функция: 1) быстрая проверка "может, уже стоит", 2) если
// нет — качаем официальный тихий установщик во временный файл, 3) запускаем его с флагами
// тихой установки и ЖДЁМ завершения, 4) удаляем скачанный файл в любом случае (успех или
// ошибка) — по прямой просьбе пользователя "скачивает устанавливает и потом удаляет".
//
// ЧЕСТНО: всё это проверено только по документированному поведению самих установщиков
// (официальные ключи /quiet у python.org, /install /quiet /norestart у vc_redist, /quiet у
// .msi через msiexec) и логически — у нас в песочнице нет настоящей Windows, чтобы вживую
// прогнать тихую установку и увидеть результат. Первый реальный прогон на чистой Windows
// пользователем — единственная настоящая проверка этой части.

func ensurePrereqs(dir string, logf func(string, ...interface{})) {
	ensurePython(dir, logf)
}

func ensurePython(dir string, logf func(string, ...interface{})) {
	tmp := filepath.Join(os.TempDir(), "busvoice_python_setup.exe")
	defer os.Remove(tmp)
	logf("скачиваю установщик Python: %s", pythonInstallerURL)
	if err := downloadFile(pythonInstallerURL, tmp); err != nil {
		logf("не удалось скачать установщик Python: %v", err)
		return
	}
	logf("запускаю тихую установку Python (/quiet InstallAllUsers=0 PrependPath=1)")
	cmd := exec.Command(tmp, "/quiet", "InstallAllUsers=0", "PrependPath=1", "Include_test=0")
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	if err := cmd.Run(); err != nil {
		logf("установка Python завершилась с ошибкой: %v", err)
		return
	}
	logf("установка Python завершена")
}

func ensureVCRedist(logf func(string, ...interface{})) {
	if vcRedistInstalled() {
		logf("Visual C++ Runtime уже установлен")
		return
	}
	logf("Visual C++ Runtime не найден — получаю прямую ссылку с Яндекс.Диска")
	href, err := yandexDiskDirectLink(vcRedistPublicURL)
	if err != nil {
		logf("не удалось получить прямую ссылку Яндекс.Диска: %v", err)
		return
	}
	tmp := filepath.Join(os.TempDir(), "busvoice_vc_redist.exe")
	defer os.Remove(tmp)
	logf("скачиваю Visual C++ Runtime")
	if err := downloadFile(href, tmp); err != nil {
		logf("не удалось скачать Visual C++ Runtime: %v", err)
		return
	}
	logf("запускаю тихую установку Visual C++ Runtime (/install /quiet /norestart)")
	cmd := exec.Command(tmp, "/install", "/quiet", "/norestart")
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	if err := cmd.Run(); err != nil {
		// у некоторых пересборок vc_redist.exe нет флага /install — пробуем вариант попроще
		cmd2 := exec.Command(tmp, "/quiet", "/norestart")
		cmd2.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
		if err2 := cmd2.Run(); err2 != nil {
			logf("установка Visual C++ Runtime завершилась с ошибкой: %v / %v", err, err2)
			return
		}
	}
	logf("установка Visual C++ Runtime завершена")
}

func ensureJava(logf func(string, ...interface{})) {
	if _, err := exec.LookPath("java.exe"); err == nil {
		logf("Java уже установлена")
		return
	}
	tmp := filepath.Join(os.TempDir(), "busvoice_java_setup.msi")
	defer os.Remove(tmp)
	logf("скачиваю установщик Java (Eclipse Adoptium JRE 17)")
	if err := downloadFile(javaInstallerURL, tmp); err != nil {
		logf("не удалось скачать установщик Java: %v", err)
		return
	}
	logf("запускаю тихую установку Java (msiexec /quiet)")
	cmd := exec.Command("msiexec", "/i", tmp, "/quiet", "/norestart")
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
	if err := cmd.Run(); err != nil {
		logf("установка Java завершилась с ошибкой: %v", err)
		return
	}
	logf("установка Java завершена")
}

// vcRedistInstalled: смотрим в реестр (как это официально описывает Microsoft) — ключ
// Installed=1 у нужной версии рантайма значит, что он стоит. Проверяем и 64-, и 32-битную
// ветку (WOW6432Node), потому что заранее не знаем разрядность установленной системы/сборки.
func vcRedistInstalled() bool {
	keys := []string{
		`HKLM\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\X64`,
		`HKLM\SOFTWARE\WOW6432Node\Microsoft\VisualStudio\14.0\VC\Runtimes\X64`,
		`HKLM\SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\X86`,
	}
	for _, k := range keys {
		out, err := exec.Command("reg", "query", k, "/v", "Installed").CombinedOutput()
		if err == nil && strings.Contains(string(out), "0x1") {
			return true
		}
	}
	return false
}

// yandexDiskDirectLink: пользователь прислал обычную публичную ссылку "посмотреть файл на
// Яндекс.Диске" — это HTML-страница, не сам файл. Официальное публичное API Яндекс.Диска
// по такой ссылке отдаёт JSON с полем "href" — настоящим прямым URL на скачивание, его и
// качаем дальше как обычный файл.
func yandexDiskDirectLink(publicURL string) (string, error) {
	api := "https://cloud-api.yandex.net/v1/disk/public/resources/download?public_key=" +
		httpQueryEscape(publicURL)
	resp, err := http.Get(api)
	if err != nil {
		return "", err
	}
	defer resp.Body.Close()
	var data struct {
		Href string `json:"href"`
	}
	if err := json.NewDecoder(resp.Body).Decode(&data); err != nil {
		return "", err
	}
	if data.Href == "" {
		return "", fmt.Errorf("Яндекс.Диск не вернул прямую ссылку (href пуст)")
	}
	return data.Href, nil
}

func httpQueryEscape(s string) string {
	r := strings.NewReplacer(
		":", "%3A", "/", "%2F", "?", "%3F", "=", "%3D", "&", "%26", " ", "%20",
	)
	return r.Replace(s)
}

func downloadFile(url, dst string) error {
	client := &http.Client{Timeout: 10 * time.Minute}
	resp, err := client.Get(url)
	if err != nil {
		return err
	}
	defer resp.Body.Close()
	if resp.StatusCode < 200 || resp.StatusCode >= 300 {
		return fmt.Errorf("HTTP %d", resp.StatusCode)
	}
	out, err := os.Create(dst)
	if err != nil {
		return err
	}
	defer out.Close()
	_, err = io.Copy(out, resp.Body)
	return err
}

// showError: единственное окно, которое показывает launcher — только когда после всех
// попыток самостоятельной установки запустить программу всё равно не получилось (раньше в
// этом случае было полное молчание, пользователь даже не понимал, что что-то пошло не так).
func showError(title, text string) {
	user32 := syscall.NewLazyDLL("user32.dll")
	proc := user32.NewProc("MessageBoxW")
	t, _ := syscall.UTF16PtrFromString(title)
	m, _ := syscall.UTF16PtrFromString(text)
	const MB_OK = 0x00000000
	const MB_ICONERROR = 0x00000010
	_, _, _ = proc.Call(0, uintptr(unsafe.Pointer(m)), uintptr(unsafe.Pointer(t)), MB_OK|MB_ICONERROR)
}
