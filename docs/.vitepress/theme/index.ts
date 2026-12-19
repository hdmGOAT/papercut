import DefaultTheme from 'vitepress/theme-without-fonts';
import '@fontsource-variable/bricolage-grotesque';
import '@fontsource-variable/instrument-sans';
import '@fontsource-variable/jetbrains-mono/wght.css';
import './style.css';
import Home from './Home.vue';
import Layout from './Layout.vue';
import Film from './Film.vue';
import CueDemo from './CueDemo.vue';

export default {
  extends: DefaultTheme,
  Layout,
  enhanceApp({ app }) {
    app.component('Home', Home).component('Film', Film).component('CueDemo', CueDemo);
  },
};
