---
name: r-ggplot2
description: >
  Builds ggplot2 figures that follow the layered grammar of graphics and
  established data visualization practice: choosing a chart for the data,
  mapping aesthetics, scales and transformations, color, overplotting,
  distributions, proportions, uncertainty, labels, grids, and small multiples,
  plus the ggplot2 4.0 API (S7 property access, ink/paper/accent themes,
  theme_sub_*(), label dictionaries, new stats and deprecations). Design rules
  come from Wilke's Fundamentals of Data Visualization and the grammar chapter
  of ggplot2: Elegant Graphics for Data Analysis. Use when creating,
  reviewing, or improving any ggplot2 plot in R.
---

# r-ggplot2

## Purpose

Produce ggplot2 figures that are correct, readable, and honest. Part 1 covers how to think about a plot (the grammar), Parts 2 and 3 what makes a plot good (design rules), and Part 4 the ggplot2 4.0 API and its deprecations.

## Sources

ggplot2 4.0.0 release notes: https://ggplot2.tidyverse.org/news/   
Book: *Fundamentals of Data Visualization*, Claus O. Wilke: https://github.com/clauswilke/dataviz (https://clauswilke.com/dataviz/)   
Book: *ggplot2: Elegant Graphics for Data Analysis* (3e), chapter "The Grammar": https://github.com/hadley/ggplot2-book/blob/main/mastery.qmd   

---

## When to use this skill

The user is creating, reviewing, or restyling a ggplot2 plot, choosing a chart type, picking colors or scales, fixing overplotting, building a multi panel figure, or asking why a plot looks wrong or misleading. For ggplot2 4.0 syntax questions alone, Part 4 is enough.

---

## Workflow

1. Read Part 4 if 4.0 features or deprecations are in play.
2. State the one point the figure must make. A figure without a point gets one invented by the reader.
3. Classify each variable (quantitative, ordered, unordered, date/time) and pick the chart from the table below.
4. Write the plot as grammar components (data, mappings, layers, scales, coord, facets, theme), one change at a time.
5. Check against the review checklist before returning code.

---

## Part 1: The layered grammar (ggplot2 book)

A plot is the combination of:

| Component | ggplot2 | Role |
|---|---|---|
| Default data + mappings | `ggplot(data, aes())` | Inherited by every layer |
| Layers (1 or more) | `geom_*()` / `stat_*()` | Each has data, mapping, stat, geom, position |
| Scales (one per aesthetic) | `scale_*()` | Data units to visual units, plus the inverse (guide) |
| Coordinate system | `coord_*()` | Combines x and y into a location; draws axes and grid |
| Faceting | `facet_wrap()` / `facet_grid()` | Small multiples over subsets |
| Theme | `theme_*()`, `theme()` | Non data ink only |

Rules that follow from the grammar:

- Aesthetics are either mapped (inside `aes()`, scaled, get a legend) or set (outside `aes()`, constant, no legend). `aes(colour = "blue")` is a bug; use `geom_point(colour = "blue")`.
- Geoms set the plot type. Named plots (scatterplot, bar chart) are just single geom cases; combine geoms freely when the question needs it.
- Grammatically valid is not the same as sensible. Lines on unordered categories or bars on a scatter are valid code and bad plots.
- Stats summarise after mapping (`geom_smooth()`, `geom_histogram()`, `stat_summary()`). Prefer summarising in a stat layer over precomputing when the raw data is also shown.
- Scaling runs transform, then stat, then train, then map. So `scale_x_log10()` changes what a stat computes; `coord_transform(x = "log10")` transforms after the stat and also bends geoms.
- Scales are trained across all layers and facets so positions line up. Free scales are allowed across facets (`scales = "free_y"`), never across layers.
- Zooming: `coord_cartesian(xlim = )` zooms without dropping data; `scale_x_continuous(limits = )` or `xlim()` removes out of range rows before stats run (changes boxplots and smooths).
- Coords change geom appearance (bars become wedges in `coord_polar()`); scales do not.
- Each layer can take its own `data`, which is how to overlay summaries, highlights, or reference sets.

```r
# Grammar, written component by component
ggplot(mpg, aes(displ, hwy)) +                       # data + default mappings
  geom_point(aes(colour = factor(cyl))) +            # layer 1: mapped colour
  geom_smooth(method = "lm", formula = y ~ x,        # layer 2: stat layer, set colour
              colour = "grey30", se = TRUE) +
  scale_colour_viridis_d(name = "Cylinders") +       # one scale per aesthetic
  coord_cartesian(ylim = c(10, 45)) +                # zoom, keep data
  facet_wrap(vars(year))                             # small multiples
```

---

## Part 2: Pick the chart for the data (Wilke)

| Data and question | Prefer | ggplot2 |
|---|---|---|
| Amounts by category | Bars (horizontal if labels are long) or dots | `geom_col()`, `geom_point()` |
| Amounts, many categories, values far from 0 | Dot plot ordered by value | `geom_point()` + `fct_reorder()` |
| Two categorical groupings | Faceted bars over grouped/dodged bars; heatmap | `facet_wrap()`, `geom_tile()` |
| One distribution | Histogram (try several bin widths) or density | `geom_histogram()`, `geom_density()` |
| Many distributions | Boxplots, violins, jittered strips, sina, ridgelines | `geom_boxplot()`, `geom_violin()`, `ggridges::geom_density_ridges()` |
| Distribution vs reference | ECDF or q-q plot | `stat_ecdf()`, `geom_qq()` + `geom_qq_line()` |
| Proportions, few parts | Pie only for halves/thirds/quarters; otherwise bars | `geom_col()`, `coord_polar()` |
| Proportions over a series | Side by side bars; stacked only for 2 parts or stacked densities | `position = "fill"` |
| Two quantitative variables | Scatter; add a smooth if trend matters | `geom_point()`, `geom_smooth()` |
| Many points | Transparency, 2D bins, hexbins, contours | `alpha`, `geom_bin_2d()`, `geom_hex()`, `geom_density_2d()` |
| Paired before/after | Slopegraph or scatter with x = y line | `geom_line(aes(group = id))`, `geom_abline()` |
| Time series | Lines (points too when sparse or irregular) | `geom_line()`, `geom_point()` |
| Estimates with uncertainty | Point + interval, graded intervals, half eye, quantile dots | `geom_pointrange()`, `ggdist::stat_halfeye()` |
| Geography | Projected map; choropleth only for densities or similar sized areas | `geom_sf()`, `coord_sf(crs = )` |

Never use 3D (gratuitous or 3 position scales). Use facets or color instead.

---

## Part 3: Design rules with ggplot2 code

### Proportional ink and axis baselines

- Bars and areas encode length from a baseline: on linear scales they start at 0; on log scales (ratios) they start at 1. If 0 is not meaningful, use points instead of bars.
- Do not truncate the y axis on bar charts. `geom_col()` already starts at 0; do not override with `limits` that cut the bar.
- Pies and treemaps encode area, which readers judge poorly. Label values directly when you use them.

```r
ggplot(df, aes(value, fct_reorder(country, value))) +
  geom_point(size = 2.5) +
  scale_x_log10(labels = scales::label_dollar(suffix = "B")) +
  labs(x = "GDP (billion USD, log scale)", y = NULL)
```

### Order matters

- Unordered categories: sort by value (`forcats::fct_reorder()`, `fct_infreq()`), never alphabetically.
- Ordered categories (age bands, Likert): keep the natural order.
- Long category labels: swap to horizontal bars instead of rotating text.
- Match legend order to data order (end of lines, stack order) with `fct_reorder2()` or explicit `breaks`.

```r
ggplot(df, aes(n, fct_reorder(category, n))) + geom_col()          # horizontal, sorted
ggplot(ts, aes(date, value, colour = fct_reorder2(group, date, value))) + geom_line()
```

### Axes and coordinates

- Same units on x and y: use `coord_equal()` and equal ranges, add `geom_abline()` for paired data.
- Ratios and fold changes: always a log scale, and name the base in the axis title ("fold change, log2 scale").
- 0 cannot appear on a log scale; use `scale_*_sqrt()` or `scales::transform_pseudo_log()` when zeros matter.
- Cyclic data (month, angle) may suit `coord_polar()`/`coord_radial()`; otherwise stay Cartesian.

```r
scale_y_continuous(transform = "log2", labels = scales::label_number(suffix = "x"))
```

### Color

Use color for one of three jobs and pick the matching scale type:

| Job | Scale type | ggplot2 |
|---|---|---|
| Distinguish unordered groups | Qualitative, 3 to 5 groups (8 at most) | `scale_colour_brewer(palette = "Dark2")`, `scale_colour_viridis_d()`, Okabe Ito via `scale_colour_manual()` |
| Represent ordered or continuous values | Sequential, dark to light | `scale_fill_viridis_c()`, `scale_fill_distiller(palette = "Blues", direction = 1)` |
| Values around a meaningful midpoint | Diverging | `scale_fill_gradient2(midpoint = )`, `scale_fill_distiller(palette = "RdBu")` |
| Highlight | Accent on grey baseline | grey for context, one saturated color for focus |

```r
okabe_ito <- c("#E69F00", "#56B4E9", "#009E73", "#F0E442",
               "#0072B2", "#D55E00", "#CC79A7", "#000000")
scale_colour_manual(values = okabe_ito)
```

Pitfalls: more than about 8 colors (label directly or facet instead), rainbow scales (`rainbow()`, `scale_colour_hue()` on continuous ideas), giving each bar its own color for decoration, red/green pairs. Check figures under color vision deficiency simulation (`colorspace::cvd_emulator()`). In 4.0 set palette defaults once with `theme(palette.colour.discrete = ...)`.

### Redundant coding and direct labels

- Encode key groups in two channels (`colour` and `shape`, or `colour` and `linetype`) so the plot survives grayscale and cvd. Give both the same `name` so ggplot2 merges them into one legend.
- Prefer direct labels over legends: label line ends or clusters with `geom_text()`/`geom_label()`, `ggrepel::geom_text_repel()`, or `geomtextpath`; then `theme(legend.position = "none")`.
- Solid filled points (`shape = 21` with fill, or 19) over open ones; solid lines over dashed ones.

```r
last <- ts |> dplyr::slice_max(date, by = group)
ggplot(ts, aes(date, value, colour = group)) +
  geom_line(linewidth = 0.8) +
  geom_text(data = last, aes(label = group), hjust = 0, nudge_x = 5) +
  scale_x_date(expand = expansion(mult = c(0.02, 0.15))) +
  theme(legend.position = "none")
```

### Overlapping points

Escalate in this order: smaller points, `alpha`, `position_jitter()` (only along a discrete axis, and say so), `geom_bin_2d()`/`geom_hex()`, `geom_density_2d()` plus facets. Jitter only discrete or rounded axes; never jitter continuous data silently.

```r
geom_point(alpha = 0.2, size = 0.8)
geom_jitter(width = 0.2, height = 0)
geom_hex(bins = 50) + scale_fill_viridis_c(transform = "log10")
```

### Distributions

- Histograms: always try several `binwidth` values; bins must be equal width. Use `boundary`/`center` so bins align with meaningful values.
- Densities: check `bw`, and use `bounds = c(0, Inf)` for variables that cannot be negative (ggplot2 3.4+).
- Do not overlay semitransparent histograms; overlay densities, facet histograms, or use ridgelines.
- Prefer boxplots, violins, strips, or sina plots over mean and error bar charts; symmetric error bars hide skew.
- Light grey box fill reads better than an outline only box.

```r
geom_histogram(binwidth = 5, boundary = 0, fill = "grey60", colour = "white")
geom_density(bounds = c(0, Inf), fill = "grey70", colour = NA)
geom_boxplot(fill = "grey90", outliers = FALSE) + geom_jitter(width = 0.15, alpha = 0.4)
```

### Proportions

- Show the parts relative to the whole and to each other; no single chart does both, so pick for the comparison that matters.
- Stacked bars only when there are 2 parts or the bottom part is the comparison; otherwise dodge or facet.
- Mosaic plots and treemaps need categories that cover all observations; label counts or percentages.

### Trends

- Show the raw points under the smooth when n allows.
- Defaults matter: state the smoother (`method`, `span`, `formula`); do not overinterpret LOESS wiggles.
- Exponential growth: fit a line on the log scale instead of an exponential fit.

```r
geom_point(alpha = 0.4) +
geom_smooth(method = "loess", span = 0.5, formula = y ~ x) +
scale_y_log10()
```

### Uncertainty

- Say which interval is shown (SD, SE, 95% CI) in the caption or legend; they are not interchangeable.
- Graded intervals (`ggdist::stat_pointinterval(.width = c(0.66, 0.95))`), half eyes, or quantile dotplots reduce the "hard boundary" misreading of error bars.
- Do not judge significance from whether error bars overlap.
- Confidence bands: `geom_ribbon()` or `geom_smooth(se = TRUE)` with low alpha.

### Balance data and context (non data ink)

- Light grid on a white background; keep only grid lines that aid the comparison (horizontal lines for bar heights, vertical for horizontal bars).
- Remove grid lines that compete with data, but do not strip all context.
- For paired data, a diagonal reference line beats a grid.
- Background panels and frames are optional; be consistent across figures.

```r
theme_minimal(base_size = 14) +
  theme_sub_panel(grid.minor = element_blank(), grid.major.x = element_blank())
```

`theme_minimal()`, `theme_bw()`, `cowplot::theme_minimal_hgrid()` / `theme_minimal_vgrid()` all fit Wilke's defaults better than `theme_grey()`.

### Text, titles, captions, and size

- Axis titles name the variable and its units ("Body mass (g)"); categorical axes need no units; drop obvious ones (`y = NULL` for category names).
- For publications, the title belongs in the caption, not in the plot. For slides, dashboards, and blogs, use `labs(title, subtitle, caption)`.
- A title states the finding ("Most developed countries have the least corruption"), not the contents ("Corruption vs HDI").
- Axis text that is too small is the most common flaw. Set `base_size` (14 or larger for slides) and preview at final size with `ggsave(width = , height = , units = "in", dpi = 300)`.
- Label a subset of points (`ggrepel`), not all of them.

### Multi panel figures

- Small multiples (`facet_*`) share scales by default; keep it that way unless panels are not meant to be compared, and say so if freed.
- Order panels meaningfully (`facet_wrap(vars(fct_reorder(g, value)))`), not alphabetically.
- Compound figures (`patchwork`): consistent colors and category order across panels, aligned axes, small unobtrusive panel tags.

```r
library(patchwork)
(p1 | p2) / p3 +
  plot_annotation(tag_levels = "a") +
  plot_layout(guides = "collect") &
  theme(plot.tag = element_text(size = 11, face = "plain"))
```

### Telling the story

- One figure, one point. Drop variables tangential to the story.
- Build up: show a simple subset before a complex figure.
- Be consistent but not repetitive: keep the visual language, vary chart types when the point changes.
- Highlight the focus with color and grey out the context (`gghighlight::gghighlight()` or a second `data =` layer).


---

## Part 4: ggplot2 4.0 API

ggplot2 4.0.0 (September 2025) moved its classes to S7 and added theme driven layer defaults. Check the installed version with `packageVersion("ggplot2")` before using anything here.

### S7 objects

Plot, theme, and element objects are S7 classes. Read properties with `@`; `$` still works for backward compatibility, but new code should use `@`. Elements validate their arguments, so a wrong type fails at creation instead of at draw time.

```r
p <- ggplot(mpg, aes(displ, hwy))
p@data                         # not p$data
element_text(hjust = "left")   # error: hjust must be numeric
```

### Theme colors drive layer defaults

The complete themes take `ink` (foreground), `paper` (background), and `accent` (highlight). Geoms pick up their default colors from these, so one call restyles every layer.

```r
ggplot(mpg, aes(displ, hwy)) +
  geom_point() +
  geom_smooth(method = "lm", formula = y ~ x) +
  theme_minimal(ink = "grey15", paper = "white", accent = "#0072B2")
```

Set finer layer defaults with `theme(geom = element_geom(...))`, and refer to theme values inside a layer with `from_theme()`:

```r
ggplot(mpg, aes(class, displ)) +
  geom_boxplot(aes(colour = from_theme(accent))) +
  theme(geom = element_geom(accent = "#D55E00", linewidth = 0.8))
```

Default palettes can live in the theme, so every plot in a report shares them:

```r
theme(
  palette.colour.discrete = c("#E69F00", "#56B4E9", "#009E73"),
  palette.fill.continuous = c("grey95", "#0072B2")
)
```

### Theme shortcuts

`theme_sub_*()` functions drop the repeated prefix from `theme()` arguments: `theme_sub_axis()` (`axis.*`), `theme_sub_axis_x()` / `_y()` and the side variants such as `theme_sub_axis_bottom()`, `theme_sub_legend()`, `theme_sub_panel()`, `theme_sub_plot()`, and `theme_sub_strip()`.

```r
theme_sub_axis_x(ticks.length = unit(2, "mm")) +
  theme_sub_panel(grid.minor = element_blank(), widths = unit(6, "cm"))
```

`margin_auto()` repeats values the way CSS does (`margin_auto(1, 2)` is 1 top and bottom, 2 left and right); `margin_part()` sets some sides and leaves the rest (`NA`) to inheritance. `theme_sub_panel(widths = , heights = )` fixes panel size, either per panel or for the whole panel area.

### Labels

* A column's `"label"` attribute becomes its default axis or legend title.
* `labs(dictionary = c(col = "Title"))` maps column names to titles across the plot.
* Titles accept functions: `scale_colour_discrete(name = toupper)`, `labs(y = \(x) paste(x, "(mm)"))`.
* Priority, lowest to highest: the `aes()` expression, `labs(dictionary)`, the column attribute, `labs()`, the scale `name`, the guide `title`.
* Named `breaks` relabel levels: `breaks = c("Long name" = "level")`.

### Discrete scales

Discrete position scales now take `palette` (uneven spacing, for example `scales::pal_manual(c(1:3, 5:7))`), `continuous.limits` (same range across facets), `minor_breaks`, and `sec.axis` (for example a second axis of group counts with `dup_axis()`).

### Positions and facets

* `nudge_x` and `nudge_y` are aesthetics, so nudges can vary by row: `geom_text(aes(nudge_x = sign(value) * 3))`.
* `aes(order = )` sets the dodge order within `position_dodge()`.
* `facet_wrap(dir = )` takes two letter codes for start corner and fill direction (`"lt"`, `"tl"`, `"lb"`, `"bl"`, `"rt"`, `"tr"`, `"rb"`, `"br"`); it replaces `as.table`.
* `facet_wrap(space = "free_x")` sizes panels by their range, as `facet_grid()` already could.
* A layer's `layout` argument places it: `"fixed"` (every panel), `"fixed_rows"` or `"fixed_cols"`, a panel number, or `NULL` (use the facet variables).

### Geom styling

* `geom_boxplot()` styles each part: `whisker.linetype`, `box.colour`, `median.linewidth`, `staplewidth`, `staple.colour`, and `outliers = FALSE` to hide outliers already shown by another layer.
* `geom_violin(quantiles = c(0.25, 0.5, 0.75), quantile.linetype = 1)` draws quantile lines.
* `geom_label()` takes `text.colour`, `border.colour`, and mapped `linetype` / `linewidth` for the border.
* `geom_area()` and `geom_ribbon()` accept a varying `fill` (a gradient along x; needs R 4.1 or later).

### New stats and coords

* `stat_manual(geom = , fun = )` applies your own function to each group's data and draws the result.
* `stat_connect()` joins points with steps or a custom shape: `geom_line(stat = "connect")`.
* `coord_cartesian(reverse = "x")` (also `"y"`, `"xy"`) reverses axes in the coord; `coord_sf()` and `coord_radial()` take `reverse` too.

### Deprecations

| Old | Use instead |
|---|---|
| `fatten` | `median.linewidth`, `middle.linewidth` |
| `draw_quantiles` | `quantiles` |
| `geom_errorbarh()` | `geom_errorbar(orientation = "y")` |
| `coord_trans()` | `coord_transform()` |
| `borders()` | `annotation_borders()` |
| `facet_wrap(as.table)` | `facet_wrap(dir)` |

Renamed for consistent `get_*()` and `set_*()` prefixes. The old names still work, but prefer the new ones:

| Old | New |
|---|---|
| `theme_get()`, `theme_set()`, `theme_update()`, `theme_replace()` | `get_theme()`, `set_theme()`, `update_theme()`, `replace_theme()` |
| `last_plot()` | `get_last_plot()` |
| `layer_data()`, `layer_grob()`, `layer_scales()` | `get_layer_data()`, `get_layer_grob()`, `get_panel_scales()` |

---

## Design checklist

Before returning a plot, confirm:

- [ ] The figure makes one stated point; the title (or caption) states it
- [ ] Chart type fits the variable types (Part 2); no 3D, no dual y axes for unrelated quantities
- [ ] Bars and areas start at 0 (linear) or 1 (log); otherwise points
- [ ] Unordered categories sorted by value; ordered ones keep their order; long labels on y
- [ ] Every axis has a title with units, or `NULL` when self evident; log axes name the base
- [ ] Color has one job, the right scale type, 8 or fewer groups, and is cvd safe
- [ ] Legend order matches data order, or labels are direct
- [ ] Overplotting handled; jitter is disclosed
- [ ] Histogram bin width and density bandwidth were checked
- [ ] Uncertainty type is stated
- [ ] Grid lines support the comparison and nothing more
- [ ] Facet scales shared unless there is a stated reason
- [ ] Text readable at the final output size (`base_size`, `ggsave()` dimensions)
- [ ] Set aesthetics are outside `aes()`; zooming uses `coord_cartesian()` when data must stay
- [ ] ggplot2 4.0 deprecations avoided and new names used (Part 4 tables)

---

## Figure review checklist

### Typography
- [ ] All text readable at print size
- [ ] Font sizes consistent (2-3 sizes max)
- [ ] Labels use natural language
- [ ] Units included where appropriate

### Colors
- [ ] Muted, not high-contrast primaries
- [ ] Colorblind-friendly palette
- [ ] Alpha used for overlapping elements

### Layout
- [ ] Labels don't overlap data or each other
- [ ] Legend appropriately positioned
- [ ] Adequate margins

### Theme
- [ ] Not using default `theme_gray()`
- [ ] Grid lines subtle or removed
- [ ] Clean white background

### Data
- [ ] Point sizes appropriate for density
- [ ] Line widths visible at publication size
- [ ] Error bars included where relevant
