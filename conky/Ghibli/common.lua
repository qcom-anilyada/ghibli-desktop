-- shared conky settings for the Ghibli widgets
return {
  background = true, double_buffer = true,
  forced_redraw = true,   -- redraw as soon as the desktop picture (_XROOTPMAP_ID) changes
  own_window = true, own_window_type = 'normal',
  own_window_transparent = true, own_window_argb_visual = false,  -- copy the wallpaper: works with or without a compositor
  own_window_hints = 'undecorated,below,sticky,skip_taskbar,skip_pager',
  use_xft = true, font = 'Space Mono:size=10', default_color = 'd8dee9',
  draw_shades = false, draw_outline = false, draw_borders = false,
  override_utf8_locale = true, text_buffer_size = 4096,
  border_inner_margin = 0, border_outer_margin = 0, border_width = 0,
}
