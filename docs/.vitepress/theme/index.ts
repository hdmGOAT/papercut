import DefaultTheme from 'vitepress/theme-without-fonts';
import '@fontsource-variable/bricolage-grotesque';
import '@fontsource-variable/instrument-sans';
import './style.css';
import Home from './Home.vue';
import Clip from './Clip.vue';
import CueDemo from './CueDemo.vue';

export default {
  extends: DefaultTheme,
  enhanceApp({ app }) {
    app.component('Home', Home).component('Clip', Clip).component('CueDemo', CueDemo);
  },
};
