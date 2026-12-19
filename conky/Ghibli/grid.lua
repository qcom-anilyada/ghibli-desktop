-- layout grid for the current screen (single source: ~/.local/share/ghibli/layout.py)
local g = { W = 2560, H = 1440, M = 32, COL = 460, WEATHER_X = 32, WEATHER_Y = 36,
            CAL_X = 32, CAL_Y = 36, CLOCK_Y = 317 }
local p = io.popen('python3 -I ' .. os.getenv('HOME') .. '/.local/share/ghibli/layout.py 2>/dev/null')
if p then
  for k, v in p:read('*a'):gmatch('([%w_]+)=(%-?%d+)') do g[k] = tonumber(v) end
  p:close()
end
-- conky multiplies window sizes and gaps by Xft.dpi/96, but the grid (and the Lua-drawn
-- clock) are in real pixels; g.px() undoes that so every screen DPI gets the same layout
g.S = 1
local r = io.popen('xprop -root RESOURCE_MANAGER 2>/dev/null')
if r then
  local dpi = tonumber(r:read('*a'):match('Xft%.dpi:\\t(%d+%.?%d*)') or '')
  r:close()
  if dpi and dpi >= 48 and dpi <= 480 then g.S = dpi / 96 end
end
function g.px(v) return math.floor(v / g.S + 0.5) end
return g
