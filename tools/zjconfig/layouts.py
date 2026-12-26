"""Shipped layout names and descriptions. Custom files are discovered separately."""

# A name is only a candidate. The runtime still checks both KDL files before
# skipping managed plugin verification, in case a local edit added a plugin.
COMPACT_LAYOUTS = {
    'default': 'Two tabs (main and shell), compact bar',
    'dev': 'Code, Git and logs tabs, compact bar',
    'minimal': 'One shell, compact bar',
}
LAYOUTS = {
    **COMPACT_LAYOUTS,
    'zjstatus': 'Two tabs with the optional numbered status bar',
}
