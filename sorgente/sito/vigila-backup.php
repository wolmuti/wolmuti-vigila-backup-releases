<?php
/**
 * Wolmuti Vigila Backup su wolmuti.com. Si usa con Code Snippets («Esegui ovunque») insieme allo snippet «wolmuti Software».
 *   - https://wolmuti.com/demo/wolmuti-vigila-backup/: la demo, cioè le pagine del programma con clienti inventati;
 *   - nelle pagine in francese, portoghese e spagnolo mette i testi di quelle lingue scritti nella voce.
 * Versione, file e repository si leggono dalla voce «vigila-backup» di Software wolmuti.
 */

if (!defined('ABSPATH')) {
	exit;
}

function wolmuti_vb_voce() {
	$cfg = function_exists('wolmuti_sw_config') ? wolmuti_sw_config() : [];
	return $cfg['vigila-backup'] ?? null;
}

/* I file della demo stanno nel repository, in v<versione>/demo/: il sito li serve da qui con una copia locale. */
add_action('init', function () {
	$radice = '/demo/wolmuti-vigila-backup';
	$via = (string) parse_url($_SERVER['REQUEST_URI'] ?? '', PHP_URL_PATH);
	if ($via === $radice) {
		wp_safe_redirect(home_url($radice . '/?demo'));
		exit;
	}
	if (strpos($via, $radice . '/') !== 0) {
		return;
	}
	$c = wolmuti_vb_voce();
	$file = substr($via, strlen($radice) + 1);
	$file = $file === '' ? 'index.html' : $file;
	$tipi = ['html' => 'text/html; charset=utf-8', 'js' => 'text/javascript; charset=utf-8', 'css' => 'text/css; charset=utf-8', 'txt' => 'text/plain; charset=utf-8', 'webp' => 'image/webp', 'png' => 'image/png', 'woff2' => 'font/woff2'];
	if (!$c || empty($c['demo']) || !preg_match('~^(?:assets/)?[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.(html|js|css|txt|webp|png|woff2)$~D', $file, $m)) {
		status_header(404);
		exit;
	}
	$su = wp_upload_dir();
	$copia = $su['basedir'] . '/wolmuti-vigila-backup-demo/' . sanitize_file_name($c['tag']) . '/' . str_replace('/', '__', $file) . '.bin';
	if (!is_file($copia)) {
		$r = wp_remote_get('https://raw.githubusercontent.com/' . $c['repo'] . '/main/' . $c['tag'] . '/demo/' . $file, ['timeout' => 20]);
		if (is_wp_error($r) || wp_remote_retrieve_response_code($r) !== 200) {
			status_header(404);
			exit;
		}
		wp_mkdir_p(dirname($copia));
		file_put_contents($copia, wp_remote_retrieve_body($r), LOCK_EX);
	}
	status_header(200);
	header('Content-Type: ' . $tipi[$m[1]]);
	header('X-Content-Type-Options: nosniff');
	header('Cache-Control: public, max-age=' . ($m[1] === 'html' ? 300 : 86400));
	header("Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'self'");
	readfile($copia);
	exit;
}, 0);

/* Descrizione e nomi dei file nella lingua della pagina, e il manuale in quella lingua per primo. */
add_filter('do_shortcode_tag', function ($html, $tag, $attr) {
	if ($tag !== 'wolmuti_download' || !is_array($attr) || ($attr['app'] ?? '') !== 'vigila-backup') {
		return $html;
	}
	$l = function_exists('pll_current_language') ? (string) pll_current_language() : '';
	$c = wolmuti_vb_voce();
	if (!$c || !in_array($l, ['fr', 'pt', 'es'], true)) {
		return $html;
	}
	$testi = [];
	if (!empty($c['descrizione_' . $l])) {
		$testi['>' . esc_html($c['descrizione_en']) . '<'] = '>' . esc_html($c['descrizione_' . $l]) . '<';
	}
	foreach ($c['file'] ?? [] as $f) {
		if (!empty($f[$l])) {
			$testi['>' . esc_html($f['en']) . '<'] = '>' . esc_html($f[$l]) . '<';
		}
	}
	$html = strtr($html, $testi);
	return preg_replace_callback('~(?:<a class="wd-btn(?: alt)?" href="[^"]*_manual_[a-z]{2}\.pdf"[^>]*>[^<]*</a>\s*)+~', function ($m) use ($l) {
		preg_match_all('~<a .*?</a>~s', $m[0], $v);
		$v = str_replace('wd-btn alt', 'wd-btn', $v[0]);
		usort($v, function ($x, $y) use ($l) {
			return (int) (strpos($y, "_manual_$l.pdf") !== false) - (int) (strpos($x, "_manual_$l.pdf") !== false);
		});
		foreach ($v as $i => $x) {
			$v[$i] = $i ? str_replace('class="wd-btn"', 'class="wd-btn alt"', $x) : $x;
		}
		return implode("\n", $v) . "\n";
	}, $html);
}, 10, 3);
