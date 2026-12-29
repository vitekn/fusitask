# Source this in a tape's hidden part: it ships a tracker, publishes its first version to a local origin, and leaves the
# shell in it, as product/tracker-repo/README.md shows. With the argument `seed`, it also publishes project SHOP with
# three epics and three tasks.
git config --global user.name "Ana Silva"
git config --global user.email ana_silva@example.com
git config --global core.pager cat
cat > ~/.nanorc <<'EOF'
unset locking
set linenumbers
syntax card "\.md$"
color brightyellow "^#.*"
color cyan "<!--.*-->"
EOF
python3 /product/ship_product.py ~/my-tracker
git init -q --bare ~/origin.git
cd ~/my-tracker
git init -q -b master
python3 git-store/install-hooks.py --tracking-root tracking --publish
git add -A
git commit -q -m "Initialize tracker"
git remote add origin ~/origin.git
git push -q -u origin master
if [ "$1" = seed ]; then
    python3 git-store/create-project.py SHOP
    # card <kind> <ID> <title>: write a card from its template.
    card() { sed "s/{{TITLE}}/$3/; s/{{.*_ID}}/$2/" "tracking/templates/$1.md" > "tracking/all_$1s/$2.md"; }
    card epic EPIC-SHOP-0001 "Checkout"
    card epic EPIC-SHOP-0002 "Payments"
    card epic EPIC-SHOP-0003 "Refunds"
    card task TASK-SHOP-0001 "Validate the shipping address"
    card task TASK-SHOP-0002 "Check the postcode"
    card task TASK-SHOP-0003 "Charge the card"
    git publish
fi
clear
