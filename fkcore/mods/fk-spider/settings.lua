-- fk-spider settings: the research keeper (runtime-global, so a running save can change them)
data:extend({
  {
    type = "string-setting",
    name = "fk-research-keep",
    setting_type = "runtime-global",
    default_value = "",
    allow_blank = true,
    order = "a",
  },
  {
    type = "int-setting",
    name = "fk-research-min",
    setting_type = "runtime-global",
    default_value = 4,
    minimum_value = 1,
    maximum_value = 7,
    order = "b",
  },
})
