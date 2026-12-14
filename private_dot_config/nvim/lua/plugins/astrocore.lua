-- AstroCore provides a central place to modify mappings, vim options, autocommands, and more!
-- Configuration documentation can be found with `:h astrocore`

---@type LazySpec
return {
  "AstroNvim/astrocore",
  ---@param opts AstroCoreOpts
  opts = function(_, opts)
    -- Neovim 0.13+ returns a dict-like table from vim.opt.diffopt:get();
    -- AstroNvim's vim.list_extend creates a mixed table that vim.opt.diffopt= rejects.
    if opts.options and opts.options.opt then
      opts.options.opt.diffopt = vim.tbl_extend("force", vim.opt.diffopt:get(), {
        algorithm = "histogram",
        linematch = 60,
      })
    end
  end,
}
