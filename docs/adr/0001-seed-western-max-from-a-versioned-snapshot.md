# Seed Western Max history from a versioned snapshot

Existing migrations populate lottery history by fetching external websites during deployment. Western Max's migration will instead create its tables and game metadata and import a validated WCLC dataset bundled with the application; subsequent draws and missed draws will be collected through the scheduler. Keeping the migration's dataset fixed after release makes historical seeding repeatable, at the cost of storing and preparing the snapshot alongside the code.
