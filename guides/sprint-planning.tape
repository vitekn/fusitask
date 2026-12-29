# Plan, reschedule, and start a sprint, with dates written as people say them. Each Wait names output the product must print, so a changed flow stops the
# tape.
Output sprint-planning.gif
Source settings.tape

Hide
Type "source /setup.sh seed"
Enter
Wait
Show

Type "# 1. Start a sprint from the template"
Enter
Sleep 1s
Type "cp tracking/templates/sprint.md tracking/all_sprints/pilot.md"
Sleep 400ms
Enter
Sleep 500ms
Type "nano tracking/all_sprints/pilot.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Ctrl+E
Backspace@50ms 9
Type "Checkout pilot"
Sleep 500ms
Down@120ms 6
Ctrl+E
Left@100ms 2
Backspace@50ms 13
Type "SPRINT-SHOP-0000"
Sleep 1s

# The schedule in plain words: any two of start, duration, and end
Down@120ms 2
Ctrl+E
Left
Type "next monday "
Sleep 1s
Down@120ms 1
Ctrl+E
Left
Type "1 week and 3 days "
Sleep 1s

# The tasks, by ID
Down@120ms 6
Ctrl+E
Enter
Type "- TASK-SHOP-0001"
Enter
Type "- TASK-SHOP-0002"
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "clear"
Enter

Type "# 2. Publish: the words become exact dates"
Enter
Sleep 1s
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /placed pilot.md as SPRINT-SHOP-0002.md[\s\S]*HEAD -> master/
Sleep 3s
Type "clear"
Enter

Type "head -n 12 tracking/all_sprints/SPRINT-SHOP-0002.md"
Sleep 400ms
Enter
Wait+Screen /FIELD_DURATION \| P10D/
Sleep 4s
Type "# Also understood: tomorrow 14:30, friday, in 3 months, 05.12, 36h"
Enter
Sleep 1s
Sleep 3s
Type "clear"
Enter

Type "# 3. Plans change: start today, end in 2 weeks"
Enter
Sleep 1s
Type "nano tracking/all_sprints/SPRINT-SHOP-0002.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 8
Ctrl+E
Left@100ms 2
Backspace@50ms 20
Type "today"
Sleep 1s

# Clear the duration: the commit computes it
Down@120ms 1
Ctrl+E
Left@100ms 2
Backspace@50ms 5
Sleep 800ms
Down@120ms 1
Ctrl+E
Left@100ms 2
Backspace@50ms 20
Type "in 2 weeks"
Sleep 1s
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /applied SPRINT-SHOP-0002[\s\S]*HEAD -> master/
Sleep 2s
Type "clear"
Enter

Type "head -n 12 tracking/all_sprints/SPRINT-SHOP-0002.md"
Sleep 400ms
Enter
Wait+Screen /FIELD_DURATION \| P14D/
Sleep 5s
Type "clear"
Enter

Type "# 4. Start the sprint: move its row from backlog to active"
Enter
Sleep 1s
Type "nano tracking/projects/SHOP/sprints/{backlog,active}.md"
Sleep 400ms
Enter
Wait+Screen /# Backlog/
Sleep 1500ms

# Cut the row, then paste it into the second file, which nano opens next
Down@120ms 2
Sleep 500ms
Ctrl+K
Sleep 1s
Ctrl+S
Sleep 800ms
Ctrl+X
Wait+Screen /# Active/
Sleep 1s
Down@120ms 1
Ctrl+U
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /updated SPRINT-SHOP-0002[\s\S]*HEAD -> master/
Sleep 2s
Type "cat tracking/projects/SHOP/sprints/active.md"
Sleep 400ms
Enter
Wait+Screen /\[RUNNING\]/
Sleep 3s
Type "clear"
Enter

Type "# 5. Work on a task: change only its status"
Enter
Sleep 1s
Type "nano tracking/all_tasks/TASK-SHOP-0001.md"
Sleep 400ms
Enter
Wait+Screen /GNU nano/
Sleep 1500ms
Down@120ms 8
Ctrl+E
Left@100ms 2
Backspace@50ms 4
Type "IN_PROGRESS"
Sleep 1s
Sleep 1500ms
Ctrl+S
Sleep 800ms
Ctrl+X
Sleep 600ms
Type "git publish"
Sleep 400ms
Enter
Wait+Screen /updated SPRINT-SHOP-0002[\s\S]*HEAD -> master/
Sleep 2s
Type "# The sprint moved the task by itself"
Enter
Sleep 1s
Type "tail -n 6 tracking/all_sprints/SPRINT-SHOP-0002.md"
Sleep 400ms
Enter
Wait+Screen /### IN_PROGRESS\n- \[TASK-SHOP-0001\]/
Sleep 5s
