# Create a project and its first task. Each Wait names output the product must print, so a changed flow stops the tape.
Output project-and-task.gif

Source settings.tape

Hide
Type "source /setup.sh"
Enter
Wait
Show

Type "# 1. Create a project with the code SHOP"
Enter
Sleep 800ms
Type "python3 git-store/create-project.py SHOP"
Sleep 400ms
Enter
Wait+Screen /tracking\/projects\/SHOP\n/
Sleep 1500ms

Type "# 2. Save and share it: commit and push in one command"
Enter
Sleep 800ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /HEAD -> master/
Sleep 4s
Type "clear"
Enter

Type "# 3. Start a task from the template, under any file name"
Enter
Sleep 800ms
Type "cp tracking/templates/task.md tracking/all_tasks/address.md"
Enter
Sleep 500ms
Type "nano tracking/all_tasks/address.md"
Sleep 400ms
Enter
Wait+Screen /TITLE/
Sleep 2s

# The title
Ctrl+E
Sleep 300ms
Backspace@60ms 9
Type "Validate the shipping address"
Sleep 1s

# The ID: 0000 asks for the next free number
Down@150ms 6
Ctrl+E
Left@100ms 2
Backspace@60ms 11
Type "TASK-SHOP-0000"
Sleep 2s

# The description
Down@150ms 4
Ctrl+E
Enter
Type "Reject an address without a postcode."
Sleep 2s
Ctrl+S
Sleep 1s
Ctrl+X
Sleep 800ms
Type "clear"
Enter

Type "# 4. Publish: 0000 becomes the next free number"
Enter
Sleep 800ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /placed address.md as TASK-SHOP-0001.md[\s\S]*HEAD -> master/
Sleep 5s
Type "clear"
Enter

Type "# 5. The task has its number, and the project links to it"
Enter
Sleep 800ms
Type "head -n 12 tracking/all_tasks/TASK-SHOP-0001.md"
Enter
Wait+Screen /FIELD_ID \| TASK-SHOP-0001/
Sleep 3s
Type "tail -n 2 tracking/projects/SHOP/readme.md"
Enter
Wait+Screen /- \[TASK-SHOP-0001\]/
Sleep 5s
