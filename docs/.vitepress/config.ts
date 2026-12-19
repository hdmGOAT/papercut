import { defineConfig } from 'vitepress';
import { GROUPS } from './tools.ts';

const repo = 'https://github.com/hdmGOAT/papercut';
export default defineConfig({
  title: 'papercut',
  description: 'Make animated videos by talking to an agent.',
  base: '/papercut/',
  cleanUrls: true,
  srcExclude: ['node_modules/**'],
  // The three fonts on every page, asked for before the stylesheet is read.
  transformHead: ({ assets }) => assets.filter((a) => /(titan-one|bricolage-grotesque-latin-wght-normal|instrument-sans-latin-wght-normal)[.\-\w]*\.woff2$/.test(a))
    .map((href) => ['link', { rel: 'preload', href, as: 'font', type: 'font/woff2', crossorigin: '' }]),
  markdown: { theme: 'dracula-soft', codeTransformers: [{ name: 'readable-comments', span: (n: any) => { n.properties.style = String(n.properties.style ?? '').replace(/#(7b7f8b|6272a4)/i, '#a9aed0'); } }] },
  themeConfig: {
    siteTitle: false,
    nav: [
      { text: 'Install', link: '/install' },
      { text: 'First video', link: '/first-video' },
      { text: 'Gallery', link: '/gallery' },
      { text: 'Tools', link: '/tools/' },
    ],
    sidebar: [
      { text: 'Start', items: [{ text: 'Install', link: '/install' }, { text: 'Your first video', link: '/first-video' }] },
      { text: 'Make', items: [{ text: 'Gallery', link: '/gallery' }, { text: 'Styles', link: '/styles' }, { text: 'What the agent reads', link: '/workflow' }] },
      { text: 'Tools', link: '/tools/', items: GROUPS.map((g) => ({ text: g.name, link: `/tools/${g.id}` })) },
    ],
    search: { provider: 'local' },
    socialLinks: [{ icon: 'github', link: repo }],
    editLink: { pattern: `${repo}/edit/main/docs/:path`, text: 'Edit this page' },
    outline: [2, 3],
  },
});
