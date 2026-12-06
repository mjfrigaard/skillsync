# Common patterns

**Pattern 1: Dual-tab module with shared utilities**

```r
lobstr::ast(
  c(
    mod_master_ui(
      mod_tab1_ui(
        utility_shared()
      ),
      mod_tab2_ui(
        utility_shared()
      )
    ),
    mod_master_server(
      mod_tab1_server(
        utility_shared(),
        utility_tab1_specific()
      ),
      mod_tab2_server(
        utility_shared(),
        utility_tab2_specific()
      )
    )
  )
)
```

**Pattern 2: Input → Processing → Output pipeline**

```r
lobstr::ast(
  c(
    mod_app_ui(
      mod_inputs_ui()
    ),
    mod_app_server(
      mod_inputs_server(),
      process_data(),  # central processing utility
      mod_outputs_server(
        format_results()  # display utility
      )
    )
  )
)
```

**Pattern 3: Nested sub-module tree**

```r
lobstr::ast(
  c(
    launch_app(
      app_ui(
        mod_dashboard_ui(
          mod_summary_ui(),
          mod_details_ui()
        )
      ),
      app_server(
        mod_dashboard_server(
          mod_summary_server(aggregate_data()),
          mod_details_server(transform_data())
        )
      )
    )
  )
)
```

---
