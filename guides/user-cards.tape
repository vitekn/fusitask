# Create a profile and assign work to it. Each Wait names output the product must print, so a changed flow stops the
# tape.
Output user-cards.gif
Source settings.tape

Hide
Type "source /setup.sh seed"
Enter
Wait
Show

Type "# 1. Create a profile card: the file name is the person"
Enter
Sleep 1s
Type "cp tracking/templates/user.md tracking/all_users/Ana_Silva.md"
Sleep 400ms
Enter
Sleep 500ms
Type "nano tracking/all_users/Ana_Silva.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Ctrl+E
Backspace@50ms 13
Type "Ana Silva"
Sleep 800ms
Down@120ms 6
Ctrl+E
Left@100ms 2
Backspace@50ms 11
Type "Ana_Silva"
Sleep 1s
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "clear"
Enter

Type "# 2. Publish the profile"
Enter
Sleep 1s
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /ANA_SILVA[\s\S]*HEAD -> master/
Sleep 3s
Type "clear"
Enter

Type "# 3. Assign a task and an epic to Ana, each in its own card"
Enter
Sleep 1s
Type "nano tracking/all_tasks/TASK-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 7
Ctrl+E
Left
Type "Ana_Silva "
Sleep 1s
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "nano tracking/all_epics/EPIC-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 7
Ctrl+E
Left
Type "Ana_Silva "
Sleep 1s
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "clear"
Enter

Type "# 4. Publish: the commit also updates the profile"
Enter
Sleep 1s
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /updated ANA_SILVA[\s\S]*HEAD -> master/
Sleep 4s
Type "clear"
Enter

Type "# 5. The profile now lists all the work"
Enter
Sleep 1s
Type "cat tracking/all_users/Ana_Silva.md"
Sleep 400ms
Enter
Wait+Screen /- \[TASK-SHOP-0001\]/
Sleep 5s
