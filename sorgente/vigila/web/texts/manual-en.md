Wolmuti Vigila Backup reads the mailbox that receives your customers' backup mails and alerts you when a backup failed, needs attention or its mail did not arrive. It works on Windows, macOS and Linux, in five languages.
> This is a **free BETA version**: it may contain bugs. Do not rely on Wolmuti Vigila Backup alone: keep checking backups in the programs that run them and try restoring them from time to time.
## 1. Installing
Download the program only from wolmuti.com: the page suggests the right file for your computer. Next to the files you find their SHA-256 fingerprints, to check that the download is intact.
### Windows
For Windows 10 (from version 1809), Windows 11 and Windows Server 2019 or later. Use the `Windows_x64_setup.exe` file, or `Windows_arm64_setup.exe` if the computer has an ARM processor: the installer tells you if you picked the wrong one. If “Windows protected your PC” appears, press More info, then Run anyway: the program is not digitally signed yet. Once installed it starts with the computer, even if nobody has signed in.
### macOS
For macOS 13 or later: one file, `macOS_universal.dmg`, for every Mac. Open it, drag the program to Applications and open it from there. The first time macOS may block it: go to System Settings, Privacy & Security, scroll down and press **Open Anyway**. From then on it starts when you sign in to the Mac.
### Linux
For distributions with systemd: Ubuntu 22.04, Debian 12, Fedora, Rocky and AlmaLinux 9, or later. The `x64` files are for Intel and AMD processors, `arm64` for ARM ones.
- Ubuntu, Debian and Mint: `sudo apt install ./file-name.deb`
- Fedora, Rocky and AlmaLinux: `sudo dnf install ./file-name.rpm`
The program becomes a service with its own user, without administrator rights. Status: `systemctl status vigila-backup`.
### Portable version
For Windows and Linux. Extract the archive to a folder and start `vigila.exe` (`vigila` on Linux). It monitors backups only while the window stays open and keeps its data next to the program, in the `Vigila Backup - dati` folder.
### First start
You use it from your browser, at `http://localhost:8420`: you can also open it from the Start menu, from Applications or from the list of programs. Read and accept the terms. Change the language at the bottom right, and the light or dark theme in **[[nav.settings]]**.
Want to see what it looks like before setting it up? Press **[[demo.start]]**: customers and mails are invented and disappear with **[[demo.stop]]**.
![Before you begin](vuoto)
## 2. Connecting the mailbox
In **[[nav.settings]]** press **[[settings.add_mailbox]]** and enter server, user and password. When you save, the program tries to sign in at once and tells you whether it works. You can connect as many mailboxes as you like.
- **Gmail and Google Workspace**: server `imap.gmail.com`, with an app password.
- **Microsoft 365**: press **[[settings.add_microsoft]]** and follow the part below. The password is typed only on Microsoft's site.
- **Other providers**: use the IMAP server they give you.
The program only reads: it never deletes, moves or marks mails as read. The first time it reads the last 7 days.
If a mailbox cannot be read for half an hour you receive an alert: without mails nobody can know how the backups are going.
### Microsoft 365
Enter a name and, if the mails arrive in a shared mailbox, its address. After **[[form.save]]** press **[[microsoft.go]]** and sign in with the account that can read the mailbox. The program only asks for permission to read mail (`Mail.Read`, or `Mail.Read.Shared` for shared mailboxes): it cannot delete, move or send anything.
Microsoft 365 usually asks for the consent of an administrator, only once per organization. The access renews itself; if the program stays off for 90 days, if you change the password or if somebody removes it, you receive an alert and sign in again.
If the program asks for the **[[microsoft.client_id]]**, an administrator registers the application in Microsoft Entra (`entra.microsoft.com`):
- In App registrations create a new registration, for a single organization or for multiple organizations.
- As platform choose “Mobile and desktop applications”, not Web, with the redirect address `http://localhost/microsoft/return`.
- In API permissions add the Microsoft Graph delegated permissions `Mail.Read`, `offline_access`, `openid` and `profile`, plus `Mail.Read.Shared` for shared mailboxes. Then grant admin consent.
- Copy the application ID into the program. If you registered it for a single organization, enter its domain too. No client secret is needed.
![Connecting a mailbox](casella)
## 3. Choosing the backups to monitor
Each backup to monitor is a **job**. The quickest way is to start from a mail already received: in **[[unmatched.title]]** press **[[unmatched.create]]** and you will find sender, subject and software already filled in. Check that the subject does not contain parts that change every day, such as dates or numbers.
- **[[jobform.match]]**: sender, subject text or mail text. If you fill in more than one field, all of them must match. Use `*@customer.com` to accept every address of that domain.
- **[[jobform.when]]**: every day, Monday to Friday, on the days you choose, or at least one every few hours. If the mail is not there by the time plus the tolerance, an alert is sent.
- **[[jobform.words]]**: needed only if the program does not understand by itself whether a backup succeeded.
![A new job](job)
### Recognized software
Veeam, Acronis, Synology, Proxmox, Duplicati and Windows Server Backup. For all the others, scripts included, the program looks in the mail for words such as “failed”, “error” or “completed”, in five languages.
## 4. Receiving alerts
In **[[nav.settings]]** choose where to receive them: **email**, **Telegram** or **Microsoft Teams**, even together. For each channel you decide which alerts to send. Then press **[[settings.test]]**.
In **[[general.title]]** you decide how often to repeat an alert while the problem remains and when to receive the summary of backups to check.
> Turn on **Daily report**: it is a message that arrives every day, even when everything is fine. If one day it is missing, the computer that monitors the backups is off, offline or stopped, and has no other way to alert you.
## 5. Everyday use
![The home page](oggi)
The **[[nav.today]]** page puts what needs you at the top: red for failed backups and missing mails, orange for those to check, green for successful ones. The word is always next to the colour.
![The details of a backup](dettaglio)
Open a backup to read the original mail and the history. **[[job.ack]]** stops the reminders of that problem; **[[job.mute]]** stops all its alerts for a day.
![Clients](clienti)
In **[[nav.clients]]** you find all the jobs with their last 14 results and a search box. In **[[nav.log]]** you see every alert, and those that could not be sent.
## 6. Data and security
Mails, history, configuration and passwords stay on your computer. Passwords are encrypted, but the key is on the same computer, because the program has to read mail on its own: protect the computer and its backup copies. The mail archive is not encrypted.
Where the data are:
- **Windows**: `C:\ProgramData\Vigila Backup`, accessible to administrators only
- **macOS**: `Library/Application Support/Vigila Backup`, in your home folder
- **Linux**: `/var/lib/vigila-backup`
To save everything, stop the program and copy the whole folder: you need both `config.yaml` and `vigila.key`. To take your data to another program press **[[export.button]]** in **[[nav.settings]]**.
### Opening it from other computers
At first the page opens only on the computer where it is installed, and anyone using that computer can open it. To add a password, or to reach it from the network, change the `web` part of the `config.yaml` file and restart the program: with `host: 0.0.0.0` a user name and password are required. The connection is not encrypted: use it only on a trusted network or through a VPN.
## 7. Updating, stopping and uninstalling
**Updating**: download the new version from wolmuti.com and install it over the old one. Configuration and history are kept, and the program copies the archive before changing its format. On Windows, if the new version does not start, the installer puts the previous one back. The program checks once a day whether there is a new version, but does not update itself.
On a Mac, if you had 0.2.0, move the old `Vigila Backup` app to the Trash after updating: it is now called `Wolmuti Vigila Backup`.
**Uninstalling**:
- **Windows**: Settings, Apps, Wolmuti Vigila Backup, Uninstall. It asks whether to delete the data too.
- **macOS**: in **[[nav.settings]]** press **[[settings.quit]]**, then drag the app to the Trash. To delete the data too, delete the folder shown above.
- **Linux**: `sudo apt remove vigila-backup` keeps the data, `sudo apt purge vigila-backup` deletes them. On Fedora and similar `sudo dnf remove vigila-backup` keeps them: to delete them, delete the folder shown above.
## 8. What has not been tested yet
- Real mails from each backup program: recognition was tested on examples. Check the first results by hand.
- Microsoft 365 mailboxes of real organizations: reading was tested with a test server that answers like Microsoft's.
- Installation on computers other than those used for the automatic tests.
- Long-term use with many mailboxes and many customers.
## 9. Support
In **[[nav.support]]** you can write to wolmuti directly from the program. **[[support.preview]]** shows everything that leaves your computer before you send it. The error log is sent only if you choose so. Or write to **support@wolmuti.com**.
© 2026 Fly System di Toto Alex – wolmuti. [[support.marks]]
