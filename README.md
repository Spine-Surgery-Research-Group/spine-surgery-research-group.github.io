# Mesfin Lab website

## See the site

Double-click `Preview.command`. It rebuilds the site and opens it in your browser. Do this after any change.

## Before it goes online

Open `settings.json` and put the lab's address between the quotes after `contact_email`. The site will refuse to publish until this is filled in.

## Add a blog post

1. Copy `posts/_template.md`.
2. Rename the copy with the date and a short name, like `2027-01-15-what-we-learned.md`.
3. Write your post and save.

The blog page and home page list it by themselves, newest first. To hold a post back, add a line `draft: yes` under the title. Files whose names start with `_` are ignored.

Posts can use headings, bold, italics, links, pictures, simple lists, quotes and code. Tables and lists inside lists are not supported.

## Change the pages

The words are in the `pages` folder: `index.html` (home), `about.html`, `projects.html`, `blog.html` and `contact.html`. Colors and layout are in `assets/site.css`. Do not edit the `public` folder, because it is replaced on every build.

## Put it online for free, when you are ready

The site is set up for GitHub Pages.

1. Make a free account at github.com and install GitHub Desktop.
2. In GitHub Desktop, add this `mesfin-lab-site` folder as a new repository and publish it. Free hosting needs the repository to be public, so untick "Keep this code private". Add only this folder, not the one above it that holds the resume.
3. On github.com, open the repository, then Settings, then Pages. Under Source, choose GitHub Actions.
4. Open the Actions tab, choose "Publish site", and press "Run workflow". The site's address appears there when it finishes.

After that, every change you push goes live by itself. You can also add a post straight on github.com: open the `posts` folder, then Add file.
