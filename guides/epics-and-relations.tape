# Build an epic tree and relate tasks. Each Wait names output the product must print, so a changed flow stops the
# tape.
Output epics-and-relations.gif
Source settings.tape

Hide
Type "source /setup.sh seed"
Enter
Wait
Show

Type "# 1. Give the Checkout epic a child epic and a task, by ID"
Enter
Sleep 1s
Type "nano tracking/all_epics/EPIC-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 10
Ctrl+E
Enter
Type "- EPIC-SHOP-0002"
Sleep 800ms
Down@120ms 1
Ctrl+E
Enter
Type "- TASK-SHOP-0003"
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /updated EPIC-SHOP-0002[\s\S]*HEAD -> master/
Sleep 3s
Type "clear"
Enter

Type "# 2. The project shows the tree: Payments is under Checkout"
Enter
Sleep 1s
Type "cat tracking/projects/SHOP/readme.md"
Sleep 400ms
Enter
Wait+Screen /\n  - \[EPIC-SHOP-0002\]/
Sleep 4s
Type "clear"
Enter

Type "# 3. Or build it here: indent Refunds under Payments"
Enter
Sleep 1s
Type "nano tracking/projects/SHOP/readme.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 14
Sleep 500ms
Type@200ms "    "
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /updated EPIC-SHOP-0003[\s\S]*HEAD -> master/
Sleep 3s
Type "clear"
Enter

Type "# 4. Payments now knows its parent and its child"
Enter
Sleep 1s
Type "cat tracking/all_epics/EPIC-SHOP-0002.md"
Sleep 400ms
Enter
Wait+Screen /has parent[\s\S]*- \[EPIC-SHOP-0003\]/
Sleep 5s
Type "clear"
Enter

Type "# 5. Relate tasks: write the relation and an ID"
Enter
Sleep 1s
Type "nano tracking/all_tasks/TASK-SHOP-0003.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 13
Ctrl+E
Enter
Type "- is blocked by TASK-SHOP-0001"
Enter
Type "- relates to TASK-SHOP-0002"
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /updated TASK-SHOP-0002[\s\S]*HEAD -> master/
Sleep 3s
Type "clear"
Enter

Type "# 6. The other tasks got their side of each relation"
Enter
Sleep 1s
Type `grep -A1 "Depends on" tracking/all_tasks/TASK-SHOP-0001.md`
Sleep 400ms
Enter
Wait+Screen /- blocks \[/
Sleep 2s
Type `grep -A1 "Depends on" tracking/all_tasks/TASK-SHOP-0002.md`
Sleep 400ms
Enter
Wait+Screen /- relates to \[/
Sleep 2s
Type "# More relations: blocks, duplicates, clones"
Enter
Sleep 1s
Sleep 4s
