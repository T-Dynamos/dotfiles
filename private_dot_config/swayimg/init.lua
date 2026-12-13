-- Swayimg configuration (~/.config/swayimg/init.lua)

--------------------------------------------------------------------------------
-- General
--------------------------------------------------------------------------------
swayimg.mode = "viewer"
swayimg.antialiasing = true
swayimg.decoration = true
swayimg.overlay = false
swayimg.exif_orientation = true

--------------------------------------------------------------------------------
-- Image list (load all images in the same folder)
--------------------------------------------------------------------------------
swayimg.imagelist.order = "numeric"
swayimg.imagelist.reverse = false
swayimg.imagelist.recursive = false
swayimg.imagelist.adjacent = true
swayimg.imagelist.fsmon = true

--------------------------------------------------------------------------------
-- Text overlay
--------------------------------------------------------------------------------
swayimg.text.visible = true
swayimg.text.font = "monospace"
swayimg.text.size = 18
swayimg.text.spacing = 0
swayimg.text.padding = 10
swayimg.text.color = 0xffcccccc
swayimg.text.background = 0x00000000
swayimg.text.shadow = 0x80000000
swayimg.text.timeout = 4
swayimg.text.status_timeout = 3

--------------------------------------------------------------------------------
-- Viewer mode
--------------------------------------------------------------------------------
swayimg.viewer.default_scale = "optimal"
swayimg.viewer.default_position = "center"
swayimg.viewer.drag_button = "MouseLeft"
swayimg.viewer.autopos = "center"
swayimg.viewer.loop = true
swayimg.viewer.preload = 2
swayimg.viewer.history = 2
swayimg.viewer.text = {
  topleft = {
    "{name}",
    "{frame.width}x{frame.height} ({sizehr})",
  },
  topright = {
    "{list.index} / {list.total}",
  },
  bottomleft = {
    "{scale}",
  },
}
swayimg.viewer.set_window_background(0xff000000)
swayimg.viewer.set_image_chessboard(20, 0xff333333, 0xff4c4c4c)

-- Exit
swayimg.viewer.on_key("Escape", function() swayimg.exit() end)
swayimg.viewer.on_key("q", function() swayimg.exit() end)

-- Next / previous image in folder
swayimg.viewer.on_key("right", function() swayimg.viewer.open("next") end)
swayimg.viewer.on_key("space", function() swayimg.viewer.open("next") end)
swayimg.viewer.on_key("n", function() swayimg.viewer.open("next") end)
swayimg.viewer.on_key("next", function() swayimg.viewer.open("next") end)

swayimg.viewer.on_key("left", function() swayimg.viewer.open("prev") end)
swayimg.viewer.on_key("p", function() swayimg.viewer.open("prev") end)
swayimg.viewer.on_key("prior", function() swayimg.viewer.open("prev") end)

-- Zoom in / out / reset
swayimg.viewer.on_key("up", function()
  swayimg.viewer.scale = swayimg.viewer.scale * 1.15
end)
swayimg.viewer.on_key("down", function()
  swayimg.viewer.scale = swayimg.viewer.scale / 1.15
end)
swayimg.viewer.on_key("equal", function()
  swayimg.viewer.scale = swayimg.viewer.scale * 1.15
end)
swayimg.viewer.on_key("minus", function()
  swayimg.viewer.scale = swayimg.viewer.scale / 1.15
end)
swayimg.viewer.on_key("0", function() swayimg.viewer.reset() end)
swayimg.viewer.on_key("backspace", function() swayimg.viewer.reset() end)

-- Pan image when zoomed (Shift + Arrows or hjkl)
local function pan(dx, dy)
  local pos = swayimg.viewer.get_position()
  swayimg.viewer.set_abs_position(pos.x + dx, pos.y + dy)
end
swayimg.viewer.on_key("Shift+left", function() pan(40, 0) end)
swayimg.viewer.on_key("Shift+right", function() pan(-40, 0) end)
swayimg.viewer.on_key("Shift+up", function() pan(0, 40) end)
swayimg.viewer.on_key("Shift+down", function() pan(0, -40) end)
swayimg.viewer.on_key("h", function() pan(40, 0) end)
swayimg.viewer.on_key("l", function() pan(-40, 0) end)
swayimg.viewer.on_key("k", function() pan(0, 40) end)
swayimg.viewer.on_key("j", function() pan(0, -40) end)

-- Mouse wheel: zoom at cursor (hold Shift to pan)
swayimg.viewer.on_scroll(function(kmods, horizontal, vertical)
  if kmods == "Shift" then
    local pos = swayimg.viewer.get_position()
    swayimg.viewer.set_abs_position(
      pos.x + math.floor(horizontal * 50),
      pos.y + math.floor(vertical * 50)
    )
  elseif vertical then
    local mouse = swayimg.get_mouse_pos()
    local scale = swayimg.viewer.scale
    swayimg.viewer.set_abs_scale(scale - scale * vertical / 10.0, mouse.x, mouse.y)
  end
end)

-- Rotate / flip / fullscreen / overlay / modes
swayimg.viewer.on_key("r", function() swayimg.viewer.rotate(90) end)
swayimg.viewer.on_key("]", function() swayimg.viewer.rotate(90) end)
swayimg.viewer.on_key("[", function() swayimg.viewer.rotate(270) end)
swayimg.viewer.on_key("m", function() swayimg.viewer.flip_vertical() end)
swayimg.viewer.on_key("Shift+m", function() swayimg.viewer.flip_horizontal() end)
swayimg.viewer.on_key("f", function() swayimg.fullscreen = not swayimg.fullscreen end)
swayimg.viewer.on_key("F11", function() swayimg.fullscreen = not swayimg.fullscreen end)
swayimg.viewer.on_key("t", function() swayimg.text.visible = not swayimg.text.visible end)
swayimg.viewer.on_key("a", function() swayimg.antialiasing = not swayimg.antialiasing end)
swayimg.viewer.on_key("Return", function() swayimg.mode = "gallery" end)
swayimg.viewer.on_key("s", function() swayimg.mode = "slideshow" end)

--------------------------------------------------------------------------------
-- Slideshow mode
--------------------------------------------------------------------------------
swayimg.slideshow.timeout = 5
swayimg.slideshow.default_scale = "fit"
swayimg.slideshow.history = 0
swayimg.slideshow.text = { topleft = { "{name}" } }
swayimg.slideshow.set_window_background("auto")

swayimg.slideshow.on_key("Escape", function() swayimg.exit() end)
swayimg.slideshow.on_key("q", function() swayimg.exit() end)
swayimg.slideshow.on_key("s", function() swayimg.mode = "viewer" end)
swayimg.slideshow.on_key("space", function() swayimg.mode = "viewer" end)
swayimg.slideshow.on_key("right", function() swayimg.slideshow.open("next") end)
swayimg.slideshow.on_key("left", function() swayimg.slideshow.open("prev") end)

--------------------------------------------------------------------------------
-- Gallery mode
--------------------------------------------------------------------------------
swayimg.gallery.thumb_size = 200
swayimg.gallery.aspect = "fill"
swayimg.gallery.padding_size = 5
swayimg.gallery.border_size = 4
swayimg.gallery.border_color = 0xffaaaaaa
swayimg.gallery.selected_scale = 1.15
swayimg.gallery.selected_color = 0xff404040
swayimg.gallery.unselected_color = 0xff202020
swayimg.gallery.window_color = 0xff000000
swayimg.gallery.hover = true
swayimg.gallery.cache = 100
swayimg.gallery.embedded_thumb = true
swayimg.gallery.text = {
  topleft = { "{name}" },
  topright = { "{list.index} / {list.total}" },
}

swayimg.gallery.on_key("Escape", function() swayimg.exit() end)
swayimg.gallery.on_key("q", function() swayimg.exit() end)
swayimg.gallery.on_key("Return", function() swayimg.mode = "viewer" end)
swayimg.gallery.on_key("s", function() swayimg.mode = "slideshow" end)
swayimg.gallery.on_key("f", function() swayimg.fullscreen = not swayimg.fullscreen end)
swayimg.gallery.on_key("F11", function() swayimg.fullscreen = not swayimg.fullscreen end)
swayimg.gallery.on_key("t", function() swayimg.text.visible = not swayimg.text.visible end)
swayimg.gallery.on_key("equal", function() swayimg.gallery.thumb_size = swayimg.gallery.thumb_size + 10 end)
swayimg.gallery.on_key("minus", function() swayimg.gallery.thumb_size = swayimg.gallery.thumb_size - 10 end)
swayimg.gallery.on_key("home", function() swayimg.gallery.select("first") end)
swayimg.gallery.on_key("end", function() swayimg.gallery.select("last") end)
swayimg.gallery.on_key("up", function() swayimg.gallery.select("up") end)
swayimg.gallery.on_key("down", function() swayimg.gallery.select("down") end)
swayimg.gallery.on_key("left", function() swayimg.gallery.select("left") end)
swayimg.gallery.on_key("right", function() swayimg.gallery.select("right") end)
swayimg.gallery.on_key("next", function() swayimg.gallery.select("pgdown") end)
swayimg.gallery.on_key("prior", function() swayimg.gallery.select("pgup") end)

swayimg.gallery.on_scroll(function(kmods, horizontal, vertical)
  if kmods == "Ctrl" and vertical then
    swayimg.gallery.thumb_size = math.max(
      swayimg.gallery.thumb_size + math.floor(-vertical / 2), 0
    )
  else
    if horizontal then
      swayimg.gallery.select(horizontal > 0 and "left" or "right")
    end
    if vertical then
      swayimg.gallery.select(vertical > 0 and "up" or "down")
    end
  end
end)
