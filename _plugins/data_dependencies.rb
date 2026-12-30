# frozen_string_literal: true

# 增量构建补上 _data 依赖：Jekyll 只记录页面用了哪些 layout / include，不记录用了哪份 _data，
# 改了书目（locked_links.yml 等），页面不会重出。这里把「提到 site.data.X 的文件」登记为依赖 _data/X，
# 其余交给 Jekyll 自己的依赖判断（页面 → layout / include → _data）。
module DataDependencies
  # 全站页面都经 default.html 读这几份对照数据，登记了等于每加一本书就全站重建；
  # 改由 compare_axis.rb 按页比对，只重出抽屉有变的页。
  SKIP = %w(compare_sources compare_local compare_locked).freeze
  EXTS = %w(yml yaml json csv tsv).freeze

  module_function

  def apply(site)
    reg = site.regenerator
    return if reg.disabled?

    meta = reg.metadata
    built_at = File.exist?(reg.metadata_file) ? File.mtime(reg.metadata_file) : Time.at(0)
    data_dir = site.in_source_dir(site.config["data_dir"])

    sources(site).each do |path, text|
      entry = meta[path] or next       # 还没有页面用到它：等它被登记后，下次构建再补
      gone = entry["deps"].select { |d| d.start_with?("#{data_dir}/") && !File.exist?(d) }
      unless gone.empty?               # 数据文件删了：去掉依赖，用到它的页面重出一次
        entry["deps"] -= gone
        reg.force(path)
      end
      text.scan(/site\.data\.([\w-]+)/).flatten.uniq.each do |name|
        next if SKIP.include?(name)

        file = EXTS.map { |e| File.join(data_dir, "#{name}.#{e}") }.find { |f| File.exist?(f) } or next
        unless meta.key?(file)
          mtime = File.mtime(file)
          meta[file] = { "mtime" => mtime, "deps" => [] }
          reg.force(file) if mtime > built_at   # 上次构建之后才改的，算有改动
        end
        entry["deps"] << file unless entry["deps"].include?(file)
      end
    end
  end

  def sources(site)
    files = Dir[site.in_source_dir("_includes", "**", "*"), site.in_source_dir("_layouts", "**", "*")].select { |f| File.file?(f) }
    list = files.map { |f| [f, File.read(f, :encoding => "UTF-8").scrub] }
    pages = site.pages.map { |p| [site.in_source_dir(p.relative_path), p.content.to_s] }
    (list + pages).select { |_, text| text.include?("site.data.") }
  end
end

Jekyll::Hooks.register(:site, :post_read) { |site| DataDependencies.apply(site) }

# 构建途中又存盘的文件：Jekyll 在渲染时才记修改时间，而内容是开头就读进来的——旧内容配上新时间，
# 下次构建就当它没改，页面一直停在旧版。凡修改时间晚于本次构建开始的，记成 0，下次必重出。
module MidBuildEdits
  def add(path)
    super.tap do
      entry = metadata[path]
      entry["mtime"] = Time.at(0) if entry && File.exist?(path) && File.mtime(path) > site.time
    end
  end
end
Jekyll::Regenerator.prepend(MidBuildEdits)
