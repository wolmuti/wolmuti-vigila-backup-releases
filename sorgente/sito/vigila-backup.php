<?php
/**
 * Wolmuti Vigila Backup su wolmuti.com. Si usa con Code Snippets («Esegui ovunque») insieme allo snippet «wolmuti Software».
 *   - https://wolmuti.com/demo/wolmuti-vigila-backup/: la demo, cioè le pagine del programma con clienti inventati;
 *   - nelle pagine in francese, portoghese e spagnolo mette i testi di quelle lingue scritti nella voce.
 *   - nella pagina del programma mette il riquadro che riconosce il computer, come nelle altre pagine;
 *   - il pulsante della demo la apre in una finestra dentro la pagina stessa, e Indietro del browser la chiude;
 *   - nella pagina Tools di ogni lingua mette la scheda del programma, prima di Wolmuti Clone.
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

/* La scheda nelle cinque pagine Tools. Il pulsante usa le parole della scheda che segue, già nella lingua della pagina. */
add_filter('the_content', function ($html) {
	$l = [51 => 'it', 58 => 'en', 205 => 'fr', 206 => 'pt', 207 => 'es'][get_the_ID()] ?? '';
	if ($l === '' || !wolmuti_vb_voce() || strpos($html, 'Wolmuti Vigila Backup') !== false) {
		return $html;
	}
	$t = [
		'it' => ['wolmuti-vigila-backup', 'Backup · Tecnici', 'Legge le mail dei backup dei clienti e ti avvisa se uno è fallito o se la mail non è arrivata.'],
		'en' => ['wolmuti-vigila-backup-en', 'Backup · Technicians', 'Reads your customers\' backup mails and alerts you when one failed or its mail did not arrive.'],
		'fr' => ['wolmuti-vigila-backup-fr', 'Sauvegarde · Techniciens', 'Lit les e-mails de sauvegarde des clients et vous prévient si l\'une a échoué ou si l\'e-mail n\'est pas arrivé.'],
		'pt' => ['wolmuti-vigila-backup-pt', 'Backup · Técnicos', 'Lê os emails das cópias dos clientes e avisa-o se uma falhou ou se o email não chegou.'],
		'es' => ['wolmuti-vigila-backup-es', 'Backup · Técnicos', 'Lee los correos de las copias de los clientes y te avisa si una ha fallado o si el correo no ha llegado.'],
	][$l];
	return preg_replace_callback('~<div class="wm-pg-card">(?:(?!<div class="wm-pg-card">).)*?<span class="wm-pg-name">Wolmuti Clone</span>.*?<a class="wm-pg-btn"[^>]*>([^<]*)</a></div></div>~s', function ($m) use ($t, $l) {
		return '<div class="wm-pg-card"><button type="button" class="wm-pg-face" aria-expanded="false"><span class="wm-pg-icon"><svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="#5BB8FF" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h18v12H3zM3 7l9 7 9-7M15 20l2 2 4-5"/></svg></span><span class="wm-pg-name">Wolmuti Vigila Backup</span><span class="wm-pg-tag">'
			. esc_html($t[1]) . '</span></button><div class="wm-pg-more"><span class="wm-pg-name">Wolmuti Vigila Backup</span><p>' . esc_html($t[2])
			. '</p><a class="wm-pg-btn" href="' . esc_url(home_url('/' . $l . '/' . $t[0] . '/')) . '">' . $m[1] . '</a></div></div>' . $m[0];
	}, $html, 1) ?? $html;
}, 1002);

/* Il riquadro che propone il file adatto al computer di chi legge, con lo stesso script delle altre pagine. Se il sito lo aggiunge già, non fa nulla. */
add_filter('the_content', function ($html) {
	if (strpos($html, 'WolmutiVigilaBackup_') === false || strpos($html, 'up-pagina') === false || strpos($html, 'class="wm-auto"') !== false || !is_singular()) {
		return $html;
	}
	$t = [
		'it' => ['per' => 'Scarica per', 'scegli' => 'Scegli il sistema', 'arm' => 'Hai un computer ARM? Scarica questa versione', 'x64' => 'Hai un computer Intel o AMD? Scarica questa versione', 'linux' => '.deb per Ubuntu, Debian e Mint; .rpm per Fedora e openSUSE; la versione portatile per tutte le altre.', 'tel' => 'Questo programma è per computer. Copia il link e aprilo dal computer.', 'copia' => 'Copia il link', 'copiato' => 'Link copiato', 'altri' => 'Tutti i file sono qui sotto.'],
		'en' => ['per' => 'Download for', 'scegli' => 'Choose your system', 'arm' => 'Have an ARM computer? Download this version', 'x64' => 'Have an Intel or AMD computer? Download this version', 'linux' => '.deb for Ubuntu, Debian and Mint; .rpm for Fedora and openSUSE; the portable version for all the others.', 'tel' => 'This program is for computers. Copy the link and open it on your computer.', 'copia' => 'Copy the link', 'copiato' => 'Link copied', 'altri' => 'All files are listed below.'],
		'fr' => ['per' => 'Télécharger pour', 'scegli' => 'Choisissez votre système', 'arm' => 'Vous avez un ordinateur ARM ? Téléchargez cette version', 'x64' => 'Vous avez un ordinateur Intel ou AMD ? Téléchargez cette version', 'linux' => '.deb pour Ubuntu, Debian et Mint ; .rpm pour Fedora et openSUSE ; la version portable pour toutes les autres.', 'tel' => 'Ce programme est destiné aux ordinateurs. Copiez le lien et ouvrez-le sur votre ordinateur.', 'copia' => 'Copier le lien', 'copiato' => 'Lien copié', 'altri' => 'Tous les fichiers sont ci-dessous.'],
		'pt' => ['per' => 'Transferir para', 'scegli' => 'Escolha o seu sistema', 'arm' => 'Tem um computador ARM? Transfira esta versão', 'x64' => 'Tem um computador Intel ou AMD? Transfira esta versão', 'linux' => '.deb para Ubuntu, Debian e Mint; .rpm para Fedora e openSUSE; a versão portátil para todas as outras.', 'tel' => 'Este programa é para computadores. Copie o link e abra-o no computador.', 'copia' => 'Copiar o link', 'copiato' => 'Link copiado', 'altri' => 'Todos os ficheiros estão abaixo.'],
		'es' => ['per' => 'Descargar para', 'scegli' => 'Elige tu sistema', 'arm' => '¿Tienes un ordenador ARM? Descarga esta versión', 'x64' => '¿Tienes un ordenador Intel o AMD? Descarga esta versión', 'linux' => '.deb para Ubuntu, Debian y Mint; .rpm para Fedora y openSUSE; la versión portátil para todas las demás.', 'tel' => 'Este programa es para ordenadores. Copia el enlace y ábrelo en tu ordenador.', 'copia' => 'Copiar el enlace', 'copiato' => 'Enlace copiado', 'altri' => 'Todos los archivos están más abajo.'],
	];
	$l = function_exists('pll_current_language') ? (string) pll_current_language() : 'en';
	$i = strpos($html, '<div class="wd-grid">');
	if ($i === false) {
		return $html;
	}
	$js = <<<'JS'
(function(){
var box=document.querySelector(".wm-auto");if(!box)return;
var t=JSON.parse(box.dataset.t),u=navigator.userAgent,os={},nomi=["Windows","macOS","Linux"];
document.querySelectorAll(".wd-grid .wd-card").forEach(function(c){var h=c.querySelector("h3"),n=h?h.textContent.trim():"";if(nomi.indexOf(n)<0)return;var a=[].slice.call(c.querySelectorAll("a.wd-btn")).filter(function(x){return !/Source/i.test(x.getAttribute("href"))});if(a.length)os[n]=a});
var tel=/Android|iPhone|iPad|iPod/i.test(u)||(/Macintosh/.test(u)&&navigator.maxTouchPoints>1);
var mio=/Windows/i.test(u)?"Windows":/Macintosh|Mac OS X/i.test(u)?"macOS":/Linux|X11|CrOS/i.test(u)?"Linux":"";
var arch="",isArm=function(a){return /arm64|aarch64/i.test(a.getAttribute("href"))};
function el(n,c,x){var e=document.createElement(n);if(c)e.className=c;if(x)e.textContent=x;return e}
function mostra(n){box.textContent="";
if(tel){box.appendChild(el("p","",t.tel));var k=el("button","wm-auto-copia",t.copia);k.type="button";k.style.marginTop="12px";k.addEventListener("click",function(){var v=location.origin+location.pathname;function ok(){k.textContent=t.copiato}if(navigator.clipboard){navigator.clipboard.writeText(v).then(ok,function(){window.prompt(t.copia,v)})}else{window.prompt(t.copia,v)}});box.appendChild(k);box.hidden=false;return}
var g=el("div","wm-auto-os");g.setAttribute("role","group");g.setAttribute("aria-label",t.scegli);
nomi.forEach(function(x){if(!os[x])return;var b=el("button","",x);b.type="button";b.setAttribute("aria-pressed",x===n?"true":"false");b.addEventListener("click",function(){mostra(x);var q=box.querySelector("[aria-pressed=true]");if(q)q.focus()});g.appendChild(b)});box.appendChild(g);
var l=os[n],x64=l.filter(function(a){return !isArm(a)})[0],arm=l.filter(isArm)[0],qui=n===mio&&arch==="arm"&&n!=="macOS",s=qui&&arm?arm:(x64||l[0]);
var a=el("a","wm-auto-giu",t.per+" "+n);a.href=s.href;box.appendChild(a);box.appendChild(el("p","",s.textContent.trim()));
var alt=s===arm?x64:arm;if(n!=="macOS"&&alt){var p=el("p"),z=el("a","",alt===arm?t.arm:t.x64);z.href=alt.href;p.appendChild(z);box.appendChild(p)}else if(qui&&!arm){box.appendChild(el("p","",t.noarm))}
if(n==="Linux")box.appendChild(el("p","",t.linux));box.appendChild(el("p","",t.altri));box.hidden=false}
var primo=os[mio]?mio:nomi.filter(function(x){return os[x]})[0];if(!primo)return;mostra(primo);
if(!tel&&navigator.userAgentData&&navigator.userAgentData.getHighEntropyValues){navigator.userAgentData.getHighEntropyValues(["architecture"]).then(function(v){if(v.architecture==="arm"){arch="arm";mostra(primo)}}).catch(function(){})}
})();
JS;
	/* In fondo alla pagina: dentro il contenuto WordPress cambierebbe i caratteri «&&». */
	add_action('wp_footer', function () use ($js) {
		echo '<script>' . $js . '</script>';
	});
	return substr_replace($html, '<div class="wm-auto" hidden data-t="' . esc_attr(wp_json_encode($t[$l] ?? $t['en'], JSON_UNESCAPED_UNICODE)) . '"></div>', $i, 0);
}, 1003);

/* La demo si apre in una finestra dentro la pagina del programma, come nelle altre pagine del sito. */
add_action('wp_footer', function () {
	if (!is_singular()) {
		return;
	}
	?>
<script>
(function () {
	var b = document.querySelector('.up-demo button[data-demo]');
	if (!b) return;
	if (!window.HTMLDialogElement) { b.parentNode.hidden = true; return; }
	if (history.state && history.state.vbDemo) history.replaceState(null, '');
	b.addEventListener('click', function () {
		var d = document.createElement('dialog'), h = document.createElement('div'), t = document.createElement('strong'), x = document.createElement('button'), f = document.createElement('iframe'), prima = document.documentElement.style.overflow;
		d.className = 'vb-demo';
		d.setAttribute('aria-label', b.dataset.titolo);
		t.textContent = f.title = b.dataset.titolo;
		x.type = 'button';
		x.textContent = '×';
		x.setAttribute('aria-label', b.dataset.chiudi);
		x.addEventListener('click', function () { d.close(); });
		f.src = b.dataset.demo;
		/* Si controlla spesso invece di aspettare «load»: con una rete lenta si può premere un collegamento prima che la schermata sia completa. */
		var visto = null, controllo = setInterval(prepara, 40);
		f.addEventListener('load', prepara);
		function prepara() {
			var w = f.contentWindow, doc = f.contentDocument;
			if (!doc || doc === visto || doc.URL === 'about:blank') return;
			visto = doc;
			/* Dentro la demo si cambia pagina senza lasciare tracce nella cronologia: così Indietro chiude subito la finestra. */
			function vai(indirizzo) { w.location.replace(new URL(indirizzo, doc.baseURI).href); }
			doc.addEventListener('keydown', function (e) { if (e.key === 'Escape') d.close(); });
			doc.addEventListener('click', function (e) {
				var a = e.target.closest('a[href]'), v = a && a.getAttribute('href');
				if (!a) return;
				e.preventDefault();
				if (v[0] === '#') { var p = doc.getElementById(v.slice(1)); if (p) { p.scrollIntoView(); p.focus(); } }
				else if (!/^[a-z]+:/i.test(v)) vai(v);
				else if (a.href.split('#')[0] === location.href.split(/[?#]/)[0]) d.close();
				else window.open(a.href, '_blank', 'noopener');
			});
			w.addEventListener('submit', function (e) {
				var m = e.target, tipo = m.dataset.demo, c = m.elements, lingua = doc.documentElement.lang, qui = w.location.pathname.split('/').pop(), dove = '';
				if (tipo === 'language' || (tipo === 'theme' && c.code.value !== lingua)) dove = qui.replace(/^[a-z]{2}-/, c.code.value + '-');
				if (tipo === 'log') dove = lingua + '-log' + (c.show.value === 'all' ? '' : '-show-' + c.show.value) + '.html';
				if (!dove) return;
				if (tipo === 'theme') try { w.localStorage.setItem('tema', c.theme.value); } catch (x) { /* senza memoria */ }
				e.preventDefault();
				e.stopImmediatePropagation();
				vai(dove);
			}, true);
		}
		function indietro() { d.close(); }
		d.addEventListener('close', function () {
			clearInterval(controllo);
			window.removeEventListener('popstate', indietro);
			if (history.state && history.state.vbDemo) history.back();
			document.documentElement.style.overflow = prima;
			d.remove();
			b.focus({ preventScroll: true });
		});
		h.append(t, x);
		d.append(h, f);
		document.body.append(d);
		document.documentElement.style.overflow = 'hidden';
		d.showModal();
		history.pushState({ vbDemo: 1 }, '');
		window.addEventListener('popstate', indietro);
	});
})();
</script>
	<?php
});
