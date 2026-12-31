Vigila Backup reads the mailbox that receives your customers' backup mails and alerts you when a backup failed, needs attention or its mail did not arrive. It works on Windows, macOS and Linux, in Italian and English.
> This is a **free BETA version**: it may contain bugs. Do not rely on Vigila Backup alone: keep checking backups in the programs that run them and try restoring them from time to time.
## 1. Installing
### Windows
For 64-bit Windows 10 (from version 1809), Windows 11 and Windows Server 2019 or later. Open the `x64-setup.exe` file. If “Windows protected your PC” appears, press More info, then Run anyway: the program is not digitally signed yet. Vigila Backup starts with the computer, even if nobody has signed in.
### macOS
For macOS 13 or later. Choose the right file: `AppleSilicon` for Macs with an M1 chip or later, `Intel` for the others. Open the `.dmg`, drag Vigila Backup to Applications and open it from there. The first time macOS may block it: go to System Settings, Privacy & Security, scroll down and press **Open Anyway**. From then on it starts when you sign in to the Mac.
### Linux
For 64-bit distributions with systemd: Ubuntu 22.04, Debian 12, Fedora, Rocky and AlmaLinux 9, or later.
- Ubuntu, Debian and Mint: `sudo apt install ./file-name.deb`
- Fedora, Rocky and AlmaLinux: `sudo dnf install ./file-name.rpm`
Vigila Backup becomes a service with its own user, without administrator rights. Status and log: `systemctl status vigila-backup`.
### Portable version
Extract the archive to a folder and start `vigila.exe` (`vigila` on Linux). It monitors backups only while the window stays open and keeps its data next to the program, in the `Vigila Backup - dati` folder.
### First start
You use Vigila Backup from your browser, at `http://localhost:8420`: you can also open it from the Start menu, from Applications or from the desktop icon. Read and accept the terms. Change the language with IT and EN at the top right.
Want to see what it looks like before setting it up? Press **See an example first**: customers and mails are invented and disappear with **Back to your data**.
![Before you begin](vuoto)
## 2. Connecting the mailbox
In **Settings** press **Add mailbox** and enter server, user and password. When you save, the program tries to sign in at once and tells you whether it works. You can connect as many mailboxes as you like.
- **Gmail and Google Workspace**: server `imap.gmail.com`, with an app password.
- **Microsoft 365**: not supported yet, because Microsoft no longer accepts sign-in with a password alone. For now forward the backup mails to a mailbox from another provider.
- **Other providers**: use the IMAP server given by the provider.
Vigila Backup only reads: it never deletes, moves or marks mails as read. The first time it reads the last 7 days.
![Connecting a mailbox](casella)
## 3. Choosing the backups to monitor
Each backup to monitor is a **job**. The quickest way is to start from a mail already received: in **Unrecognized mail** press **Create a job from this mail** and you will find sender, subject and software already filled in. Check that the subject does not contain parts that change every day, such as dates or numbers.
- **How to recognize the mail**: sender, subject text or mail text. If you fill in more than one field, all of them must match. Use `*@customer.com` to accept every address of that domain.
- **When it must arrive**: every day, Monday to Friday, on the days you choose, or at least one every few hours. If the mail is not there by the time plus the tolerance, an alert is sent.
- **Words that decide the result**: needed only if the program does not understand by itself whether a backup succeeded.
![A new job](job)
### Recognized software
Veeam, Acronis, Synology, Proxmox, Duplicati and Windows Server Backup. For all the others, scripts included, the program looks in the mail for Italian and English words such as “failed”, “error”, “completed”.
## 4. Receiving alerts
In **Settings** choose where to receive them: **email**, **Telegram** or **Microsoft Teams**, even together. For each channel you decide which alerts to send. Then press the test notification button.
In **General** you decide how often to repeat an alert while the problem remains and when to receive the summary of backups to check.
> Test the alerts from time to time. If the computer running Vigila Backup is off or has no network, it cannot alert you.
## 5. Everyday use
![The Today page](oggi)
The **Today** page puts what needs you at the top: red for failed backups and missing mails, yellow for those to check.
![The details of a backup](dettaglio)
Open a backup to read the original mail and the history. Acknowledging a problem stops its reminders; muting stops all its alerts for 24 hours.
![Clients](clienti)
In **Clients** you find all the jobs with their last 14 results: green successful, yellow to check, red failed.
## 6. Data and security
Mails, history, configuration and passwords stay on your computer. Passwords are encrypted, but the key is on the same computer, because the program has to read mail on its own: protect the computer and its backup copies. The mail archive is not encrypted.
Where the data are:
- **Windows**: `C:\ProgramData\Vigila Backup`, accessible to administrators only
- **macOS**: `Library/Application Support/Vigila Backup`, in your home folder
- **Linux**: `/var/lib/vigila-backup`
To save everything, stop the program and copy the whole folder: you need both `config.yaml` and `vigila.key`.
### Opening it from other computers
At first the page opens only on the computer where it is installed, and anyone using that computer can open it. To add a password, or to reach it from the network, change the `web` part of the `config.yaml` file and restart the program: with `host: 0.0.0.0` a user name and password are required. The connection is not encrypted: use it only on a trusted network or through a VPN.
## 7. Updating, stopping and uninstalling
**Updating**: download the new version from wolmuti.com and install it over the old one. Configuration and history are kept. The program checks once a day whether there is a new version, but does not update itself.
**Uninstalling**:
- **Windows**: Settings, Apps, Vigila Backup, Uninstall. It asks whether to delete the data too.
- **macOS**: in the Settings of Vigila Backup press **Stop Vigila Backup**, then drag the app to the Trash.
- **Linux**: `sudo apt remove vigila-backup` keeps the data, `sudo apt purge vigila-backup` deletes them. On Fedora and similar `sudo dnf remove vigila-backup` keeps them.
## 8. What has not been tested yet
- Real mails from each backup program: recognition was tested on examples. Check the first results by hand.
- Installation on computers other than those used for the automatic tests.
- Long-term use with many mailboxes and many customers.
## 9. Support
In **Support** you can write to wolmuti directly from the program. The error log is sent only if you choose so, and you can read it first. Or write to **support@wolmuti.com**.
