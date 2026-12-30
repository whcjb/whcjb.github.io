# frozen_string_literal: true

# 对照抽屉（_includes/compare-commentary-*.html）的两件事放在构建时按真实页面算，不靠章号推：
# 1. page.cmp_en：中文页对应的英文页地址。只认站里真有的页，所以分段页（1-14-20）、序言、导论、合参都对得上，不会跳到该章第一页或 404。
#    page.cmp_auto：layout 没接对照组件、但有英文对应页的正文页，由 default.html 挂抽屉（只有「对比英文版」一项）。
# 2. 增量构建：每页记下「自己抽屉用到的数据」的指纹，变了才重出这一页。
#    default.html 全站共用，直接登记对 compare_*.yml 的依赖会一改就全站重建（见 data_dependencies.rb 的 SKIP）。
require "digest"

module CompareAxis
  BODY = %r!(?:-chapter|-preface|-appendix|-essay|\Acalvin-en|\Acalvin-sermon|\Abonar-leviticus)\z!
  KEY  = "compare_axis"

  module_function

  def twin(url, page, urls)
    list = []
    list << url.sub("/zh/", "/") if url.include?("/zh/")
    m = url.match(%r!\A/(calvin|mhenry|bridges)/([^/]+)/(.+)\z!)
    list << "/#{m[1]}/#{m[2]}-en/#{m[3]}" if m && !m[2].end_with?("-en")
    list << page.data["en_url"].to_s
    list.find { |u| u != url && urls.include?(u) }
  end

  # 与 compare-commentary-head.html 里 book_id 的归一一致：romans-en → romans，jeremiah-1 → jeremiah
  def book(url, page, entry)
    return entry["b"] if entry

    (page.data["book_id"] || url.split("/")[2]).to_s.split("/").first.to_s.sub("-en", "").sub(%r!-\d+\z!, "")
  end

  def apply(site)
    # 线上没有 compare_local，用 compare_locked（加密壳页）
    tables = [site.data["compare_local"] ? "compare_local" : "compare_locked", "compare_sources"].map { |n| site.data[n] }.select { |t| t.is_a?(Hash) }
    urls = site.pages.map(&:url).to_set
    reg = site.regenerator
    # 有旧构建记录却没有指纹 = 本插件头一次载入：正文页全部重出一次
    old = reg.disabled? || reg.metadata.empty? ? nil : (reg.metadata.dig(KEY, "sig") || {})
    digests = Hash.new { |h, b| h[b] = Digest::MD5.hexdigest(tables.map { |t| t.dig("sources", b) }.inspect) }
    sig = {}

    site.pages.each do |page|
      next unless page.data["layout"].to_s.match?(BODY)

      url = page.url
      entry = tables.map { |t| (t["pages"] || {})[url] }.compact.first
      en = twin(url, page, urls)
      if en
        page.data["cmp_en"] = en
        page.data["cmp_auto"] = url.split("/")[1]
      end
      sig[url] = Digest::MD5.hexdigest([digests[book(url, page, entry)], entry, en].inspect)
      page.data["regenerate"] = true if old && old[url] != sig[url]
    end
    reg.metadata[KEY] = { "mtime" => Time.at(0), "deps" => [], "sig" => sig } unless reg.disabled?
  end
end

Jekyll::Hooks.register(:site, :post_read) { |site| CompareAxis.apply(site) }
