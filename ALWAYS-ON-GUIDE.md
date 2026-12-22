# Always-on dashboard for your Kindle Paperwhite (10th generation, software 5.16.4)

Written 22 December 2026. Jailbreak tools change often, so check each step
against the official page at kindlemodding.org before you start.

**What you get:** the Kindle shows your dashboard picture all the time, updates it
every 15 minutes from 6 AM to midnight, and shows a "sleeping" screen overnight.
It must stay on its charger.

**Risks, in plain words:**
- A jailbreak can go wrong and leave the Kindle stuck (a "brick"). It is rare,
  but it has happened, including to a Paperwhite of your kind during testing.
- Amazon may refuse warranty help for a modified Kindle.
- Some Amazon features (store, sync) may stop working well.
- After the jailbreak, Amazon software updates stay blocked.

---

## Step 0 (do this first): stop the Kindle from updating

Your software, 5.16.4, can be jailbroken with **WinterBreak**. If the Kindle
updates itself to 5.18.1 or newer, WinterBreak stops working. So until you
finish:

1. Keep **Airplane mode** on whenever you aren't using Wi-Fi.
2. Make sure the Kindle is **registered** to your Amazon account
   (Settings > Your Account). WinterBreak needs this.
3. Follow kindlemodding.org's advice on "filling" the Kindle with files so
   it has no room for an update, if their wizard says your device needs it.

## Step 1: check the route with the official wizard

Open kindlemodding.org on your computer, open the **Jailbreaking Wizard**, pick
"Kindle Paperwhite (10th generation)" and software 5.16.4. It should point you
to **WinterBreak**. If it points somewhere else, follow the wizard, and tell me.

## Step 2: jailbreak with WinterBreak (about 15 minutes, needs a computer)

Summary of the official WinterBreak page (follow the page itself while you do it):

1. On your computer, download `WinterBreak.tar.gz` from the official
   WinterBreak page and unzip it with 7-Zip (twice: .tar.gz, then .tar).
2. On the Kindle, turn **Airplane mode on**, then restart it
   (Settings > Device Options > Restart).
3. Connect the Kindle by USB and copy **everything** from the unzipped folder
   onto the Kindle's main drive, including the hidden folder
   `.active_content_sandbox`. Do not unzip straight onto the Kindle.
4. Eject the Kindle properly, then open the **Kindle Store**. When it asks,
   turn Airplane mode off.
5. Tap the **WinterBreak** icon. Wait about 30 seconds. Text appears and the
   screen restarts. If nothing happens, try once more.
6. Afterwards: delete any filler files and any `.bin` files on the Kindle's
   main drive.

## Step 3: install the jailbreak basics

On kindlemodding.org, open the **"What's Next"** section after WinterBreak and
install, in order: the **hotfix** (keeps the jailbreak after restarts),
**KUAL** (a menu for add-ons) and **MRPI** (an add-on installer). The page has
the right files for your model.

## Step 4: put the dashboard on the Kindle

1. On your computer, download the release file from
   github.com/pascalw/kindle-dash/releases (the newest, v1.0.0-beta.4,
   file ending in `.tgz`) and unzip it.
2. Connect the Kindle by USB. On its main drive, make a folder called
   `dashboard` and copy everything from the unzipped release into it.
3. From the `kindle/dashboard` folder in your kindle-dashboard repository,
   copy these files over the ones in the Kindle's `dashboard` folder:
   - `dash.sh` (a version made for a Kindle that stays plugged in)
   - `local/env.sh` (India time, every 15 minutes, 6 AM to midnight)
   - `local/fetch-dashboard.sh` (downloads your dashboard picture)
4. From the `kindle/extensions` folder in your repository, copy the folder
   `kindle-dash` into the Kindle's `extensions` folder (KUAL makes that folder).
5. Eject the Kindle and put it on its charger.

## Step 5: start it

Open **KUAL** (it appears as a book in your library) and tap
**Kindle Dashboard**. After about 15 seconds the dashboard appears.

**To stop it:** hold the power button for about 15 seconds until the Kindle
restarts. It goes back to normal.

**If the screen stays blank or shows an error:** restart it as above, connect
it by USB and send me the file `dashboard/logs/dash.log`. I'll fix it.

---

Sources: kindlemodding.org (WinterBreak, Jailbreaking Wizard, What's Next);
github.com/pascalw/kindle-dash (MIT licence, by Pascal Widdershoven).
