-- Namespace headings by their source chapter. Pandoc's global duplicate suffixes
-- are not stable cross-chapter links; assign local identifiers before splitting.
function Pandoc(doc)
  local chapter = ''
  local seen = {}
  return doc:walk({Header = function(h)
    if h.level == 1 then
      chapter = h.identifier
      seen = {}
    else
      -- Reparse the heading alone to obtain Pandoc's local automatic identifier.
      local heading = pandoc.read(string.rep('#', h.level) .. ' ' .. pandoc.utils.stringify(h.content), 'markdown')
      local id = heading.blocks[1].identifier
      local count = seen[id] or 0
      seen[id] = count + 1
      if count > 0 then id = id .. '-' .. count end
      h.identifier = chapter .. '--' .. id
    end
    return h
  end})
end
