# Comment on a task. Each Wait names output the product must print, so a changed flow stops the
# tape.
Output comments.gif
Source settings.tape

Hide
Type "source /setup.sh seed"
Enter
Wait
Show

Type "# 1. Once per clone: set the account that signs your comments"
Enter
Sleep 1s
Type "git config fusitask.account Ana_Silva"
Sleep 400ms
Enter
Sleep 1s
Type "clear"
Enter

Type "# 2. Write a comment: a COMMENT heading and your text"
Enter
Sleep 1s
Type "nano tracking/all_tasks/TASK-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 18
Ctrl+E
Enter
Type "### COMMENT"
Enter
Type "The address check needs the postcode first."
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /applied TASK-SHOP-0001[\s\S]*HEAD -> master/
Sleep 2s
Type "clear"
Enter

Type "# 3. The commit added an ID, your name, and the time"
Enter
Sleep 1s
Type "tail -n 7 tracking/all_tasks/TASK-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /\*\*Ana Silva\*\*/
Sleep 5s
Type "clear"
Enter

Type "# 4. Add another one in the same place"
Enter
Sleep 1s
Type "nano tracking/all_tasks/TASK-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 18
Ctrl+E
Enter
Type "### COMMENT"
Enter
Type "Postcodes now come from the carrier."
Enter
Type ""
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /applied TASK-SHOP-0001[\s\S]*HEAD -> master/
Sleep 2s
Type "clear"
Enter

Type "# 5. Comments stay in order, oldest first"
Enter
Sleep 1s
Type "tail -n 13 tracking/all_tasks/TASK-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /postcode first[\s\S]*from the carrier/
Sleep 5s
Type "clear"
Enter

Type "# 6. A published comment cannot be deleted"
Enter
Sleep 1s
Type "nano tracking/all_tasks/TASK-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 19
Sleep 500ms
Ctrl+K
Sleep 250ms
Ctrl+K
Sleep 250ms
Ctrl+K
Sleep 250ms
Ctrl+K
Sleep 250ms
Ctrl+K
Sleep 250ms
Ctrl+K
Sleep 250ms
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /mismatches the pattern/
Sleep 5s
Type "# Bring the card back"
Enter
Sleep 1s
Type "git restore --source=HEAD --staged --worktree tracking/all_tasks/TASK-SHOP-0001.md"
Sleep 400ms
Enter
Sleep 1s
Type "tail -n 13 tracking/all_tasks/TASK-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /Bring[\s\S]*postcode first[\s\S]*from the carrier/
Sleep 4s
