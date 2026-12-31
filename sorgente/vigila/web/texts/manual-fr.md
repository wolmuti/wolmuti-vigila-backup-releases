Wolmuti Vigila Backup lit la boîte e-mail qui reçoit les rapports de sauvegarde de vos clients et vous prévient si une sauvegarde a échoué, demande votre attention ou si son e-mail n'est pas arrivé. Il fonctionne sous Windows, macOS et Linux, en cinq langues.
> Ceci est une version **BETA gratuite** : elle peut contenir des erreurs. Ne vous fiez pas uniquement à Wolmuti Vigila Backup : continuez à vérifier les sauvegardes dans les programmes qui les exécutent et essayez de temps en temps de les restaurer.
## 1. Installer
Téléchargez le programme uniquement depuis wolmuti.com : la page propose elle-même le bon fichier pour votre ordinateur. À côté des fichiers se trouvent leurs empreintes SHA-256, pour vérifier que le téléchargement est intact.
### Windows
Pour Windows 10 (à partir de la version 1809), Windows 11 et Windows Server 2019 ou ultérieurs. Utilisez le fichier `Windows_x64_setup.exe`, ou `Windows_arm64_setup.exe` si l'ordinateur a un processeur ARM : en cas d'erreur, l'installateur vous le dit. Si « Windows a protégé votre ordinateur » apparaît, cliquez sur Informations complémentaires, puis sur Exécuter quand même : le programme n'est pas encore signé numériquement. Une fois installé, il démarre avec l'ordinateur, même si personne n'a ouvert de session.
### macOS
Pour macOS 13 ou ultérieur : un seul fichier, `macOS_universal.dmg`, pour tous les Mac. Ouvrez-le, faites glisser le programme dans Applications et ouvrez-le depuis ce dossier. La première fois, macOS peut le bloquer : allez dans Réglages Système, Confidentialité et sécurité, descendez et cliquez sur **Ouvrir quand même**. Ensuite, il démarre à l'ouverture de votre session.
### Linux
Pour les distributions avec systemd : Ubuntu 22.04, Debian 12, Fedora, Rocky et AlmaLinux 9, ou ultérieures. Les fichiers `x64` sont pour les processeurs Intel et AMD, `arm64` pour les processeurs ARM.
- Ubuntu, Debian et Mint : `sudo apt install ./nom-du-fichier.deb`
- Fedora, Rocky et AlmaLinux : `sudo dnf install ./nom-du-fichier.rpm`
Le programme devient un service avec son propre utilisateur, sans droits d'administrateur. État : `systemctl status vigila-backup`.
### Version portable
Pour Windows et Linux. Extrayez l'archive dans un dossier et lancez `vigila.exe` (`vigila` sous Linux). Elle surveille les sauvegardes seulement tant que la fenêtre reste ouverte et garde ses données à côté du programme, dans le dossier `Vigila Backup - dati`.
### Premier démarrage
On l'utilise depuis le navigateur, à l'adresse `http://localhost:8420` : vous pouvez aussi l'ouvrir depuis le menu Démarrer, les Applications ou la liste des programmes. Lisez et acceptez les conditions. La langue se change en bas à droite, le thème clair ou sombre dans **[[nav.settings]]**.
Vous voulez le voir avant de le configurer ? Cliquez sur **[[demo.start]]** : les clients et les e-mails sont inventés et disparaissent avec **[[demo.stop]]**.
![Avant de commencer](vuoto)
## 2. Connecter la boîte e-mail
Dans **[[nav.settings]]**, cliquez sur **[[settings.add_mailbox]]** et saisissez serveur, utilisateur et mot de passe. À l'enregistrement, le programme essaie tout de suite de se connecter et vous dit si cela fonctionne. Vous pouvez connecter autant de boîtes que vous voulez.
- **Gmail et Google Workspace** : serveur `imap.gmail.com`, avec un mot de passe d'application.
- **Microsoft 365** : appuyez sur **[[settings.add_microsoft]]** et suivez la partie ci-dessous. Le mot de passe se saisit seulement sur le site de Microsoft.
- **Autres fournisseurs** : utilisez le serveur IMAP qu'ils vous indiquent.
Le programme lit seulement : il ne supprime pas, ne déplace pas et ne marque pas les e-mails comme lus. La première fois, il lit les 7 derniers jours.
Si une boîte reste illisible pendant une demi-heure, vous recevez une alerte : sans e-mails, personne ne peut savoir comment vont les sauvegardes.
### Microsoft 365
Écrivez un nom et, si les e-mails arrivent dans une boîte partagée, son adresse. Après **[[form.save]]**, appuyez sur **[[microsoft.go]]** et connectez-vous avec le compte qui peut lire la boîte. Le programme demande seulement l'autorisation de lire les e-mails (`Mail.Read`, ou `Mail.Read.Shared` pour les boîtes partagées) : il ne peut rien supprimer, déplacer ni envoyer.
En général, Microsoft 365 demande le consentement d'un administrateur, une seule fois par organisation. L'accès se renouvelle tout seul ; si le programme reste éteint pendant 90 jours, si vous changez le mot de passe ou si quelqu'un le retire, vous recevez une alerte et vous vous reconnectez.
Si le programme demande l'**[[microsoft.client_id]]**, un administrateur enregistre l'application dans Microsoft Entra (`entra.microsoft.com`) :
- Dans Inscriptions d'applications, créez une nouvelle inscription, pour une seule organisation ou pour plusieurs.
- Comme plateforme, choisissez « Applications mobiles et de bureau », et non Web, avec l'adresse de retour `http://localhost/microsoft/return`.
- Dans Autorisations d'API, ajoutez les autorisations déléguées de Microsoft Graph `Mail.Read`, `offline_access`, `openid` et `profile`, plus `Mail.Read.Shared` pour les boîtes partagées. Accordez ensuite le consentement administrateur.
- Copiez l'ID d'application dans le programme. Si vous l'avez enregistrée pour une seule organisation, écrivez aussi son domaine. Aucun secret client n'est nécessaire.
![Connecter une boîte e-mail](casella)
## 3. Choisir les sauvegardes à surveiller
Chaque sauvegarde à surveiller est une **tâche**. Le plus rapide est de partir d'un e-mail déjà reçu : dans **[[unmatched.title]]**, cliquez sur **[[unmatched.create]]** ; expéditeur, objet et programme sont déjà remplis. Vérifiez que l'objet ne contient pas de parties qui changent chaque jour, comme des dates ou des numéros.
- **[[jobform.match]]** : expéditeur, texte de l'objet ou texte de l'e-mail. Si vous remplissez plusieurs champs, tous doivent correspondre. Avec `*@client.fr` vous acceptez toutes les adresses de ce domaine.
- **[[jobform.when]]** : chaque jour, du lundi au vendredi, les jours de votre choix, ou au moins un toutes les quelques heures. Si l'e-mail n'est pas là à l'heure prévue plus la tolérance, l'alerte part.
- **[[jobform.words]]** : utiles seulement si le programme ne comprend pas tout seul si une sauvegarde a réussi.
![Une nouvelle tâche](job)
### Programmes reconnus
Veeam, Acronis, Synology, Proxmox, Duplicati et Windows Server Backup. Pour tous les autres, scripts compris, le programme cherche dans l'e-mail des mots comme « échec », « erreur » ou « terminé », en cinq langues.
## 4. Recevoir les alertes
Dans **[[nav.settings]]**, choisissez où les recevoir : **e-mail**, **Telegram** ou **Microsoft Teams**, même ensemble. Pour chaque canal, vous décidez quelles alertes envoyer. Cliquez ensuite sur **[[settings.test]]**.
Dans **[[general.title]]**, vous décidez à quelle fréquence répéter une alerte tant que le problème demeure et à quelle heure recevoir le résumé des sauvegardes à vérifier.
> Activez **Rapport quotidien** : c'est un message qui arrive chaque jour, même si tout va bien. S'il manque un jour, l'ordinateur qui surveille les sauvegardes est éteint, hors réseau ou arrêté, et n'a pas d'autre moyen de vous prévenir.
## 5. L'utiliser chaque jour
![La page d'accueil](oggi)
La page **[[nav.today]]** met en haut ce qui a besoin de vous : rouge pour les sauvegardes échouées et les e-mails manquants, orange pour celles à vérifier, vert pour celles réussies. Le mot est toujours à côté de la couleur.
![Le détail d'une sauvegarde](dettaglio)
Ouvrez une sauvegarde pour lire l'e-mail original et l'historique. **[[job.ack]]** arrête les rappels de ce problème ; **[[job.mute]]** arrête toutes ses alertes pendant un jour.
![Les clients](clienti)
Dans **[[nav.clients]]**, vous trouvez toutes les tâches avec leurs 14 derniers résultats et un champ de recherche. Dans **[[nav.log]]**, vous voyez toutes les alertes, et celles qui n'ont pas pu être envoyées.
## 6. Données et sécurité
Mails, historique, configuration et mots de passe restent sur votre ordinateur. Les mots de passe sont chiffrés, mais la clé est sur le même ordinateur, car le programme doit lire les e-mails tout seul : protégez l'ordinateur et ses copies de sauvegarde. L'archive des e-mails n'est pas chiffrée.
Où sont les données :
- **Windows** : `C:\ProgramData\Vigila Backup`, accessible aux administrateurs seulement
- **macOS** : `Bibliothèque/Application Support/Vigila Backup`, dans votre dossier de départ
- **Linux** : `/var/lib/vigila-backup`
Pour tout sauvegarder, arrêtez le programme et copiez le dossier entier : il faut à la fois `config.yaml` et `vigila.key`. Pour emporter vos données dans un autre programme, cliquez sur **[[export.button]]** dans **[[nav.settings]]**.
### L'ouvrir depuis d'autres ordinateurs
Au départ, la page s'ouvre seulement sur l'ordinateur où il est installé, et toute personne utilisant cet ordinateur peut l'ouvrir. Pour ajouter un mot de passe, ou pour y accéder depuis le réseau, modifiez la partie `web` du fichier `config.yaml` et redémarrez le programme : avec `host: 0.0.0.0`, nom d'utilisateur et mot de passe sont obligatoires. La liaison n'est pas chiffrée : utilisez-la seulement sur un réseau de confiance ou à travers un VPN.
## 7. Mettre à jour, arrêter et désinstaller
**Mettre à jour** : téléchargez la nouvelle version depuis wolmuti.com et installez-la par-dessus l'ancienne. Configuration et historique sont conservés, et le programme copie l'archive avant d'en changer le format. Sous Windows, si la nouvelle version ne démarre pas, l'installateur remet la précédente. Le programme vérifie une fois par jour s'il existe une nouvelle version, mais ne se met pas à jour tout seul.
Sur Mac, si vous aviez la 0.2.0, mettez l'ancienne app `Vigila Backup` à la Corbeille après la mise à jour : elle s'appelle maintenant `Wolmuti Vigila Backup`.
**Désinstaller** :
- **Windows** : Paramètres, Applications, Wolmuti Vigila Backup, Désinstaller. On vous demande s'il faut aussi supprimer les données.
- **macOS** : dans **[[nav.settings]]**, cliquez sur **[[settings.quit]]**, puis mettez l'app à la Corbeille. Pour supprimer aussi les données, supprimez le dossier indiqué ci-dessus.
- **Linux** : `sudo apt remove vigila-backup` conserve les données, `sudo apt purge vigila-backup` les supprime. Sous Fedora et similaires, `sudo dnf remove vigila-backup` les conserve : pour les supprimer, supprimez le dossier indiqué ci-dessus.
## 8. Ce qui n'a pas encore été testé
- Les vrais e-mails de chaque programme de sauvegarde : la reconnaissance a été testée sur des exemples. Vérifiez les premiers résultats à la main.
- Les boîtes Microsoft 365 de vraies organisations : la lecture a été testée avec un serveur de test qui répond comme celui de Microsoft.
- L'installation sur des ordinateurs autres que ceux des tests automatiques.
- Une utilisation prolongée avec beaucoup de boîtes et de clients.
## 9. Assistance
Dans **[[nav.support]]**, vous pouvez écrire à wolmuti directement depuis le programme. **[[support.preview]]** montre tout ce qui part avant l'envoi. Le journal des erreurs part seulement si vous le choisissez. Ou écrivez à **support@wolmuti.com**.
© 2026 Fly System di Toto Alex – wolmuti. [[support.marks]]
