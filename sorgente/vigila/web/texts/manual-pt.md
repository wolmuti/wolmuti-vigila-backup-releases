O Wolmuti Vigila Backup lê a caixa de correio onde chegam os emails das cópias de segurança dos seus clientes e avisa-o se uma cópia falhou, se precisa de atenção ou se o email não chegou. Funciona em Windows, macOS e Linux, em cinco línguas.
> Esta é uma versão **BETA gratuita**: pode conter erros. Não confie apenas no Wolmuti Vigila Backup: continue a verificar as cópias nos programas que as executam e experimente de vez em quando restaurá-las.
## 1. Instalar
Descarregue o programa apenas de wolmuti.com: a página propõe o ficheiro certo para o seu computador. Junto aos ficheiros encontra as impressões SHA-256, para confirmar que a transferência está íntegra.
### Windows
Para Windows 10 (a partir da versão 1809), Windows 11 e Windows Server 2019 ou posteriores. Use o ficheiro `Windows_x64_setup.exe`, ou `Windows_arm64_setup.exe` se o computador tiver um processador ARM: se se enganar, o instalador avisa. Se aparecer «O Windows protegeu o seu PC», prima Mais informações e depois Executar mesmo assim: o programa ainda não está assinado digitalmente. Depois de instalado, arranca com o computador, mesmo que ninguém tenha iniciado sessão.
### macOS
Para macOS 13 ou posterior: um só ficheiro, `macOS_universal.dmg`, para todos os Mac. Abra-o, arraste o programa para Aplicações e abra-o a partir daí. Da primeira vez o macOS pode bloqueá-lo: vá a Definições do Sistema, Privacidade e segurança, desça e prima **Abrir mesmo assim**. A partir daí arranca quando inicia sessão no Mac.
### Linux
Para distribuições com systemd: Ubuntu 22.04, Debian 12, Fedora, Rocky e AlmaLinux 9, ou posteriores. Os ficheiros `x64` são para processadores Intel e AMD, `arm64` para os ARM.
- Ubuntu, Debian e Mint: `sudo apt install ./nome-do-ficheiro.deb`
- Fedora, Rocky e AlmaLinux: `sudo dnf install ./nome-do-ficheiro.rpm`
O programa torna-se um serviço com um utilizador próprio, sem permissões de administrador. Estado: `systemctl status vigila-backup`.
### Versão portátil
Para Windows e Linux. Extraia o arquivo para uma pasta e inicie `vigila.exe` (em Linux, `vigila`). Vigia as cópias só enquanto a janela estiver aberta e guarda os dados junto ao programa, na pasta `Vigila Backup - dati`.
### Primeiro arranque
Usa-se no navegador, no endereço `http://localhost:8420`: também o pode abrir no menu Iniciar, nas Aplicações ou na lista de programas. Leia e aceite as condições. A língua muda-se em baixo à direita, o tema claro ou escuro em **[[nav.settings]]**.
Quer ver como é antes de o configurar? Prima **[[demo.start]]**: os clientes e os emails são inventados e desaparecem com **[[demo.stop]]**.
![Antes de começar](vuoto)
## 2. Ligar a caixa de correio
Em **[[nav.settings]]** prima **[[settings.add_mailbox]]** e escreva servidor, utilizador e palavra-passe. Ao guardar, o programa tenta logo o acesso e diz-lhe se funciona. Pode ligar todas as caixas que quiser.
- **Gmail e Google Workspace**: servidor `imap.gmail.com`, com uma palavra-passe de aplicação.
- **Microsoft 365**: prima **[[settings.add_microsoft]]** e siga a parte abaixo. A palavra-passe escreve-se só no site da Microsoft.
- **Outros fornecedores**: use o servidor IMAP que lhe indicarem.
O programa só lê: não apaga, não move e não marca os emails como lidos. Da primeira vez lê os últimos 7 dias.
Se durante meia hora não for possível ler uma caixa, recebe um aviso: sem emails ninguém pode saber como estão as cópias.
### Microsoft 365
Escreva um nome e, se os emails chegam a uma caixa partilhada, o endereço dela. Depois de **[[form.save]]** prima **[[microsoft.go]]** e aceda com a conta que pode ler a caixa. O programa só pede permissão para ler o correio (`Mail.Read`, ou `Mail.Read.Shared` para as caixas partilhadas): não pode eliminar, mover nem enviar nada.
Normalmente o Microsoft 365 pede o consentimento de um administrador, uma só vez por organização. O acesso renova-se sozinho; se o programa ficar desligado 90 dias, se mudar a palavra-passe ou se alguém o retirar, recebe um aviso e repete-o.
Se o programa pedir o **[[microsoft.client_id]]**, um administrador regista a aplicação no Microsoft Entra (`entra.microsoft.com`):
- Em Registos de aplicações crie um novo registo, para uma só organização ou para várias.
- Como plataforma escolha «Aplicações móveis e de ambiente de trabalho», e não Web, com o endereço de retorno `http://localhost/microsoft/return`.
- Em Permissões de API adicione as permissões delegadas do Microsoft Graph `Mail.Read`, `offline_access`, `openid` e `profile`, mais `Mail.Read.Shared` para as caixas partilhadas. Depois conceda o consentimento do administrador.
- Copie para o programa o ID da aplicação. Se a registou para uma só organização, escreva também o domínio dela. Não é preciso nenhum segredo do cliente.
![Ligar uma caixa de correio](casella)
## 3. Escolher as cópias a vigiar
Cada cópia a vigiar é uma **tarefa**. O mais rápido é partir de um email já recebido: em **[[unmatched.title]]** prima **[[unmatched.create]]** e encontra já preenchidos remetente, assunto e programa. Verifique que o assunto não contém partes que mudam todos os dias, como datas ou números.
- **[[jobform.match]]**: remetente, texto do assunto ou texto do email. Se preencher mais de um campo, todos têm de corresponder. Com `*@cliente.pt` aceita todos os endereços desse domínio.
- **[[jobform.when]]**: todos os dias, de segunda a sexta, nos dias que escolher, ou pelo menos um de tantas em tantas horas. Se o email não chegar até à hora prevista mais a tolerância, o aviso é enviado.
- **[[jobform.words]]**: só são precisas se o programa não perceber sozinho se uma cópia foi bem-sucedida.
![Uma nova tarefa](job)
### Programas reconhecidos
Veeam, Acronis, Synology, Proxmox, Duplicati e Windows Server Backup. Para todos os outros, incluindo scripts, o programa procura no email palavras como «falhou», «erro» ou «concluído», em cinco línguas.
## 4. Receber os avisos
Em **[[nav.settings]]** escolha onde os quer receber: **email**, **Telegram** ou **Microsoft Teams**, também em conjunto. Para cada canal decide que avisos enviar. Depois prima **[[settings.test]]**.
Em **[[general.title]]** decide de quanto em quanto tempo repetir um aviso enquanto o problema se mantiver e a que horas receber o resumo das cópias a verificar.
> Ative **Relatório diário**: é uma mensagem que chega todos os dias, mesmo quando está tudo bem. Se um dia faltar, o computador que vigia as cópias está desligado, sem rede ou parado, e não tem outra forma de o avisar.
## 5. Usá-lo todos os dias
![A página inicial](oggi)
A página **[[nav.today]]** põe em cima o que precisa de si: vermelho para as cópias falhadas e os emails em falta, laranja para as que há que verificar, verde para as bem-sucedidas. A palavra está sempre junto da cor.
![O detalhe de uma cópia](dettaglio)
Abra uma cópia para ler o email original e o histórico. **[[job.ack]]** para os lembretes desse problema; **[[job.mute]]** para todos os seus avisos durante um dia.
![Os clientes](clienti)
Em **[[nav.clients]]** encontra todas as tarefas com os últimos 14 resultados e um campo de pesquisa. Em **[[nav.log]]** vê todos os avisos e os que não foi possível enviar.
## 6. Dados e segurança
Emails, histórico, configuração e palavras-passe ficam no seu computador. As palavras-passe estão cifradas, mas a chave está no mesmo computador, porque o programa tem de ler o correio sozinho: proteja o computador e as respetivas cópias de segurança. O arquivo dos emails não está cifrado.
Onde estão os dados:
- **Windows**: `C:\ProgramData\Vigila Backup`, acessível só aos administradores
- **macOS**: `Biblioteca/Application Support/Vigila Backup`, na sua pasta pessoal
- **Linux**: `/var/lib/vigila-backup`
Para guardar tudo, pare o programa e copie a pasta inteira: são precisos tanto `config.yaml` como `vigila.key`. Para levar os dados para outro programa prima **[[export.button]]** em **[[nav.settings]]**.
### Abri-lo a partir de outros computadores
De início, a página abre só no computador onde está instalado, e qualquer pessoa que use esse computador pode abri-la. Para acrescentar uma palavra-passe, ou para aceder pela rede, altere a parte `web` do ficheiro `config.yaml` e reinicie o programa: com `host: 0.0.0.0` o nome de utilizador e a palavra-passe são obrigatórios. A ligação não é cifrada: use-a só numa rede de confiança ou através de uma VPN.
## 7. Atualizar, parar e desinstalar
**Atualizar**: descarregue a nova versão de wolmuti.com e instale-a por cima da antiga. A configuração e o histórico mantêm-se, e o programa copia o arquivo antes de lhe mudar o formato. No Windows, se a nova versão não arrancar, o instalador repõe a anterior. O programa verifica uma vez por dia se há uma versão nova, mas não se atualiza sozinho.
No Mac, se tinha a 0.2.0, mova a antiga app `Vigila Backup` para o Lixo depois de atualizar: agora chama-se `Wolmuti Vigila Backup`.
**Desinstalar**:
- **Windows**: Definições, Aplicações, Wolmuti Vigila Backup, Desinstalar. Pergunta-lhe se quer eliminar também os dados.
- **macOS**: em **[[nav.settings]]** prima **[[settings.quit]]** e depois arraste a app para o Lixo. Para eliminar também os dados, apague a pasta indicada acima.
- **Linux**: `sudo apt remove vigila-backup` conserva os dados, `sudo apt purge vigila-backup` elimina-os. No Fedora e semelhantes, `sudo dnf remove vigila-backup` conserva-os: para os eliminar, apague a pasta indicada acima.
## 8. O que ainda não foi testado
- Os emails verdadeiros de cada programa de cópias: o reconhecimento foi testado com exemplos. Verifique os primeiros resultados à mão.
- As caixas Microsoft 365 de organizações verdadeiras: a leitura foi testada com um servidor de teste que responde como o da Microsoft.
- A instalação em computadores diferentes dos usados nos testes automáticos.
- O uso prolongado com muitas caixas e muitos clientes.
## 9. Assistência
Em **[[nav.support]]** pode escrever à wolmuti diretamente a partir do programa. **[[support.preview]]** mostra tudo o que sai antes de o enviar. O registo de erros só é enviado se o escolher. Ou escreva para **support@wolmuti.com**.
© 2026 Fly System di Toto Alex – wolmuti. [[support.marks]]
