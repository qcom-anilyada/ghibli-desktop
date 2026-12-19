-- Cairo-drawn dot-matrix clock cluster (frame 2/6 style)
require 'cairo'
pcall(require, 'cairo_xlib')
local HOME = os.getenv('HOME')
local function rgb(h) return tonumber(h:sub(1,2),16)/255, tonumber(h:sub(3,4),16)/255, tonumber(h:sub(5,6),16)/255 end
local function font(cr, face, size, bold, italic)
  cairo_select_font_face(cr, face, italic and CAIRO_FONT_SLANT_ITALIC or CAIRO_FONT_SLANT_NORMAL,
                         bold and CAIRO_FONT_WEIGHT_BOLD or CAIRO_FONT_WEIGHT_NORMAL)
  cairo_set_font_size(cr, size)
end
local function width(cr, s) local e = cairo_text_extents_t:create(); cairo_text_extents(cr, s, e); return e.x_advance end
local function text(cr, s, x, y, hex, a)
  local r, g, b = rgb(hex); cairo_set_source_rgba(cr, r, g, b, a or 1)
  cairo_move_to(cr, x, y); cairo_show_text(cr, s)
end
function conky_draw_clock()
  if conky_window == nil then return end
  local cs = cairo_xlib_surface_create(conky_window.display, conky_window.drawable,
                                       conky_window.visual, conky_window.width, conky_window.height)
  local cr = cairo_create(cs)
  local x0, base = 10, 112
  font(cr, 'Space Mono', 14); text(cr, os.getenv('USER') or '', x0 + 4, 26, 'bf616a')
  font(cr, 'Doto Round', 92, true)
  local day = os.date('%d'); local dw = width(cr, day)
  text(cr, day, x0, base, 'eceff4')
  local tx = x0 + dw + 150
  local tm = os.date('%H:%M'); local tw = width(cr, tm)
  text(cr, tm, tx, base, 'eceff4')
  font(cr, 'Space Mono', 20); text(cr, os.date('%b'), x0 + dw + 14, base + 30, 'd8dee9')
  text(cr, os.date('%a'), x0 + dw + 72, base + 56, 'd8dee9')
  local cx = tx + tw + 50
  local rows = { {'CPU', conky_parse('${cpu cpu0}') .. '%', 'd8dee9'},
                 {'RAM', conky_parse('${memperc}') .. '%', 'd8dee9'},
                 {'Disk', conky_parse('${fs_used_perc /}') .. '%', 'bf616a'} }
  font(cr, 'Space Mono', 16)
  for i, r in ipairs(rows) do
    local y = 46 + (i - 1) * 42
    text(cr, '|', cx, y, '7b88a1'); text(cr, r[1] .. ': ' .. r[2], cx + 24, y, r[3])
  end
  cairo_destroy(cr); cairo_surface_destroy(cs)
end
