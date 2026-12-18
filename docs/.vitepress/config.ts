import { defineConfig } from 'vitepress';
import { GROUPS } from './tools.ts';

const repo = 'https://github.com/hdmGOAT/papercut';
export default defineConfig({
  title: 'papercut',
  description: 'Make animated videos by talking to an agent.',
  base: '/papercut/',
  cleanUrls: true,
  srcExclude: ['node_modules/**'],
  themeConfig: {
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
