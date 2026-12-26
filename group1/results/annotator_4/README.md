Annotator 4, 02.11.2026

&nbsp;

Documenting steps and ideas for cell annotation for globias workshop.

&nbsp;

I have not used napari before but heard about it, it's actually easy to operate. I learned the shortcuts on the keyboard fast and could switch between brush and bucket.

I also tried the polygon tool at the start but think I like the brush annotations more so I stick to it.&nbsp;

For some scenes I annotated the objects on the side of ROI. These could be cells but I bet these are trash debris or something else.&nbsp;

IMHO I would filter these in postprocess, for example&nbsp;

- everything with N (e.g. 20pix) away from the boundary of just touching the boundary.  
- Or everything that is of the size \< M pix^2

&nbsp;

\-\> decided to save the "all" annotations separately and for "\_cells" one I manually filter out all the boundary stuff.&nbsp;

\-\> Uploaded my results to gdrive.

&nbsp;

DL evaluation:

start with claude, using TUI: TODO

&nbsp;