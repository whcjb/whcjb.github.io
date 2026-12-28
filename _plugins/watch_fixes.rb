# frozen_string_literal: true

# 修 jekyll serve 的文件监视（只影响本地 serve / --watch）：
# 1. macOS 会偶尔短暂拒绝访问「文稿」目录（Errno::EPERM），listen 不处理，监视线程当场退出，
#    网页照常供应但从此不再重建（2026-12-22 的 4000 有日志为证）。改成稍等重试，仍不行就跳过该目录并告警。
# 2. jekyll-watch 不认 exclude 里的通配符（"*_raw"），翻译缓存每写一个文件都触发重建。改成按通配符忽略。
begin
  require "jekyll-watch"
rescue LoadError
  nil
end

if defined?(Jekyll::Watcher) && defined?(Listen::Directory)
  module WatchFixes
    RETRIES = 5

    module Scan
      def scan(snapshot, rel_path, options)
        tries = 0
        begin
          super
        rescue SystemCallError => e
          tries += 1
          if tries <= RETRIES
            sleep 0.5
            retry
          end
          Jekyll.logger.warn "Watcher:", "跳过 #{rel_path}（#{e.class}），监视继续"
        end
      end
    end

    module Watch
      private

      def listen_ignore_paths(options)
        globs = Array(options["exclude"]).map(&:to_s).select { |e| e.include?("*") }
        super + globs.map do |g|
          %r!\A#{Regexp.escape(g.chomp("/")).gsub('\*\*', ".*").gsub('\*', "[^/]*")}(?:/|\z)!
        end
      end

      # 重建时碰上同样的短暂拒绝，原来是报错了事、这次改动就漏了；改成重试
      def process(site, time)
        tries = 0
        begin
          site.process
          Jekyll.logger.info "", "...done in #{Time.now - time} seconds."
        rescue SystemCallError => e
          tries += 1
          if tries <= RETRIES
            sleep 1
            retry
          end
          Jekyll.logger.warn "Error:", e.message
        rescue StandardError => e
          Jekyll.logger.warn "Error:", e.message
          Jekyll.logger.warn "Error:", "Run jekyll build --trace for more information."
        end
        Jekyll.logger.info ""
      end
    end
  end

  Listen::Directory.singleton_class.prepend(WatchFixes::Scan)
  Jekyll::Watcher.singleton_class.prepend(WatchFixes::Watch)
end
