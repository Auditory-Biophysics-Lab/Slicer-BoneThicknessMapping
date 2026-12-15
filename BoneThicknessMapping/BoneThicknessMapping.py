import inspect
import os
import time
import colorsys

import ctk
import numpy
import qt
import slicer
import vtk
from slicer.ScriptedLoadableModule import *


class InterfaceTools:
    def __init__(self):
        pass

    @staticmethod
    def build_vertical_space(height=18):
        s = qt.QWidget()
        s.setFixedSize(10, height)
        return s

    @staticmethod
    def build_dropdown(title, disabled=False):
        d = ctk.ctkCollapsibleButton()
        d.text = title
        d.enabled = not disabled
        d.collapsed = disabled
        return d

    @staticmethod
    def build_frame():
        g = qt.QFrame()
        g.setFrameStyle(3)
        return g

    @staticmethod
    def build_volume_selector(on_click=None):
        s = slicer.qMRMLNodeComboBox()
        s.nodeTypes = ["vtkMRMLScalarVolumeNode"]
        s.noneEnabled = True
        s.addEnabled = False
        s.renameEnabled = True
        s.setMRMLScene(slicer.mrmlScene)
        s.setCurrentNode(None)
        if on_click is not None:
            s.connect("currentNodeChanged(bool)", on_click)
        return s

    @staticmethod
    def build_model_selector(on_click=None):
        s = slicer.qMRMLNodeComboBox()
        s.nodeTypes = ["vtkMRMLModelNode"]
        s.noneEnabled = True
        s.addEnabled = False
        s.renameEnabled = True
        s.setMRMLScene(slicer.mrmlScene)
        s.setCurrentNode(None)
        if on_click is not None:
            s.connect("currentNodeChanged(bool)", on_click)
        return s

    @staticmethod
    def build_combo_box(items, current_index_changed):
        comboBox = qt.QComboBox()
        comboBox.addItems(items)
        comboBox.setFixedWidth(350)
        comboBox.connect("currentIndexChanged(QString)", current_index_changed)
        box = qt.QHBoxLayout()
        box.addStretch()
        box.addWidget(comboBox)
        return box

    @staticmethod
    def build_spin_box(minimum, maximum, click=None, decimals=0, step=1.0, initial=0.0, width=None):
        box = qt.QDoubleSpinBox()
        box.setMinimum(minimum)
        box.setMaximum(maximum)
        box.setSingleStep(step)
        box.setDecimals(decimals)
        box.setValue(initial)
        if width is not None:
            box.setFixedWidth(width)
        if click is not None:
            box.connect("valueChanged(double)", click)
        return box

    @staticmethod
    def build_radio_button(title, on_click, checked=False, tooltip=None, width=None):
        b = qt.QRadioButton(title)
        b.connect("clicked(bool)", on_click)
        b.setChecked(checked)
        if tooltip is not None:
            b.setToolTip(tooltip)
        if width is not None:
            b.setFixedWidth(width)
        return b

    @staticmethod
    def build_label(text, width=None):
        b = qt.QLabel(text)
        if width is not None:
            b.setFixedWidth(width)
        return b

    @staticmethod
    def build_icon_button(icon_path, on_click, width=50, tooltip=None):
        module_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
        rel_path = icon_path.lstrip("/\\")
        path = os.path.join(module_dir, rel_path)
        b = qt.QToolButton()
        if os.path.isfile(path):
            icon = qt.QPixmap(path).scaled(qt.QSize(16, 16), qt.Qt.KeepAspectRatio, qt.Qt.SmoothTransformation)
            b.setIcon(qt.QIcon(icon))
        else:
            b.setText("Fit")
        b.setFixedSize(width, 24)
        if tooltip is not None:
            b.setToolTip(tooltip)
        b.connect("clicked(bool)", on_click)
        return b

    @staticmethod
    def build_min_max(initial, decimals=2, step=0.1, lb=0.0, hb=1000.0, units="mm", min_text="MIN: ", max_text="MAX: "):
        def set_min(value):
            initial[0] = value

        def set_max(value):
            initial[1] = value

        box = qt.QHBoxLayout()
        box.addStretch()
        box.addWidget(InterfaceTools.build_label(min_text, 40))
        lowerSb = InterfaceTools.build_spin_box(lb, hb, decimals=decimals, step=step, initial=initial[0], click=set_min, width=80)
        box.addWidget(lowerSb)
        box.addWidget(InterfaceTools.build_label(units, 50))
        box.addWidget(InterfaceTools.build_label(max_text, 40))
        higherSb = InterfaceTools.build_spin_box(lb, hb, decimals=decimals, step=step, initial=initial[1], click=set_max, width=80)
        box.addWidget(higherSb)
        box.addWidget(InterfaceTools.build_label(units, 30))

        def set_boxes(value=None, enabled=None):
            if value is not None:
                set_min(value[0])
                lowerSb.setValue(value[0])
                set_max(value[1])
                higherSb.setValue(value[1])
            if enabled is not None:
                lowerSb.enabled = enabled
                higherSb.enabled = enabled

        return box, set_boxes


class BoneThicknessMappingInputMode:
    VOLUME = "volume"
    MODEL = "model"


class BoneThicknessMappingType:
    THICKNESS = "Thickness to dura"
    AIR_CELL = "Distance to first air cell"


class BoneSegmentationLowerBound:
    MANUAL = "Manual"
    CLINICAL = "Clinical CT"
    CONE_BEAM = "Cone Beam CT"


class BoneDepthMappingPresets:
    MANUAL = "Manual"
    BCI601 = "BCI 601"
    BCI602 = "BCI 602"


class BoneThicknessMappingState:
    WAITING = 1
    READY = 2
    EXECUTING = 3


class BoneThicknessMappingQuality:
    VERY_LOW = "VERY LOW (ray every 4 dimensional units)"
    LOW = "LOW (ray every 2 dimensional units)"
    MEDIUM = "MEDIUM (ray every 1 dimensional unit)"
    HIGH = "HIGH (ray every 0.5 dimensional units)"
    VERY_HIGH = "VERY HIGH (ray every 0.25 dimensional units)"
    EXTREME = "EXTREME (ray every 0.125 dimensional units)"


class HitPoint:
    def __init__(self, pid, point):
        self.pid = pid
        self.point = point
        self.normal = [0.0, 0.0, 0.0]


class BoneThicknessMapping(ScriptedLoadableModule):
    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        self.parent.title = "Bone Thickness Mapping"
        self.parent.categories = ["Shape Analysis"]
        self.parent.dependencies = []
        self.parent.contributors = ["Evan Simpson (Western University)"]
        self.parent.helpText = (
            "The following module will segment a volume or use an existing 3D model, "
            "cast rays in one direction to calculate thickness, and render a "
            "gradient visualization on the 3D surface model."
            "\n[Version 1.2-2020.06.18 / Updated for 3D Slicer 5.12]"
        )
        self.parent.acknowledgementText = (
            "This module was originally developed by Evan Simpson at The University of Western "
            "Ontario in the HML/SKA Auditory Biophysics Lab."
        )


class BoneThicknessMappingWidget(ScriptedLoadableModuleWidget):
    def __init__(self, parent=None):
        ScriptedLoadableModuleWidget.__init__(self, parent)
        self.state = BoneThicknessMappingState.WAITING
        self.inputMode = BoneThicknessMappingInputMode.VOLUME
        self.status, self.progress = "N/A", 0
        self.thicknessScalarArray, self.airCellScalarArray = None, None
        self.thicknessColourNode, self.airCellColourNode = None, None
        self.modelPolyData = None
        self.segmentationBounds = None
        self.topLayerPolyData = None
        self.hitPointList = None
        self.modelNode = None

        self.CONFIG_precision = 1.0
        self.CONFIG_rayCastAxis = ctk.ctkAxesWidget.Left
        self.CONFIG_segmentThresholdRange = [600.0, 3071.0]
        self.CONFIG_regionOfInterest = [-100.0, 100.0]
        self.CONFIG_minMaxAirCell = [0.0, 4.0]
        self.CONFIG_minMaxSkullThickness = [0.0, 8.7]
        self.CONFIG_mmOfAirPastBone = 4.0

        self.infoLabel = None
        self.inputModeVolumeRadio = None
        self.inputModeModelRadio = None
        self.volumeSelector = None
        self.modelSelector = None
        self.volumeRowWidget = None
        self.modelRowWidget = None
        self.autoSegmentGroupBox = None
        self.configuration_tools = None
        self.statusLabel = None
        self.executeButton = None
        self.progressBar = None
        self.resultSection = None
        self.displayThicknessSelector = None
        self.displayFirstAirCellSelector = None
        self.displayScalarBarCheckbox = None

    def setup(self):
        ScriptedLoadableModuleWidget.setup(self)
        self.layout.addLayout(self.build_input_tools())
        self.layout.addLayout(self.build_execution_tools())
        self.layout.addLayout(self.build_result_tools())
        self.layout.addStretch()
        BoneThicknessMappingLogic.reset_view(ctk.ctkAxesWidget.Left)
        self.update_all()
        slicer.app.aboutToQuit.connect(self.release_memory)

    def build_input_tools(self):
        layout = qt.QVBoxLayout()

        # Input mode selector
        self.inputModeVolumeRadio = InterfaceTools.build_radio_button(
            "Input Volume (Auto-segment)",
            lambda: self.click_input_mode(BoneThicknessMappingInputMode.VOLUME),
            checked=True,
        )
        self.inputModeModelRadio = InterfaceTools.build_radio_button(
            "Input Model (Existing 3D mesh)",
            lambda: self.click_input_mode(BoneThicknessMappingInputMode.MODEL),
            checked=False,
        )
        modeBox = qt.QHBoxLayout()
        modeBox.addWidget(self.inputModeVolumeRadio)
        modeBox.addWidget(self.inputModeModelRadio)
        modeBox.addStretch()

        # Volume selector row
        self.volumeSelector = InterfaceTools.build_volume_selector(on_click=self.click_input_selector)
        self.volumeRowWidget = qt.QWidget()
        volRowLayout = qt.QHBoxLayout(self.volumeRowWidget)
        volRowLayout.setContentsMargins(0, 0, 0, 0)
        volRowLayout.addWidget(InterfaceTools.build_label("Input Volume:", 90))
        volRowLayout.addWidget(self.volumeSelector)
        volRowLayout.addWidget(
            InterfaceTools.build_icon_button(
                "/Resources/Icons/fit.png",
                on_click=lambda: BoneThicknessMappingLogic.reset_view(self.CONFIG_rayCastAxis),
                tooltip="Reset 3D view.",
            )
        )

        # Model selector row
        self.modelSelector = InterfaceTools.build_model_selector(on_click=self.click_input_selector)
        self.modelRowWidget = qt.QWidget()
        modRowLayout = qt.QHBoxLayout(self.modelRowWidget)
        modRowLayout.setContentsMargins(0, 0, 0, 0)
        modRowLayout.addWidget(InterfaceTools.build_label("Input Model:", 90))
        modRowLayout.addWidget(self.modelSelector)
        modRowLayout.addWidget(
            InterfaceTools.build_icon_button(
                "/Resources/Icons/fit.png",
                on_click=lambda: BoneThicknessMappingLogic.reset_view(self.CONFIG_rayCastAxis),
                tooltip="Reset 3D view.",
            )
        )
        self.modelRowWidget.setVisible(False)

        form = qt.QFormLayout()
        form.addRow(qt.QLabel("Select an input volume (auto-segment) or an existing 3D model to calculate thickness."))
        form.addRow("Input Source: ", modeBox)
        form.addRow(self.volumeRowWidget)
        form.addRow(self.modelRowWidget)
        self.infoLabel = qt.QLabel()
        form.addWidget(self.infoLabel)

        title = qt.QHBoxLayout()
        module_dir = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
        logo_path = os.path.join(module_dir, "Resources", "Icons", "logo.png")
        if os.path.isfile(logo_path):
            icon = qt.QPixmap(logo_path).scaled(qt.QSize(240, 400), qt.Qt.KeepAspectRatio, qt.Qt.SmoothTransformation)
            logo = qt.QLabel()
            logo.setPixmap(icon)
            title.addWidget(logo)

        layout.addLayout(title)
        layout.addLayout(form)
        layout.setMargin(10)
        return layout

    def build_configuration_tools(self):
        self.configuration_tools = InterfaceTools.build_dropdown("Configuration")
        layout = qt.QFormLayout(self.configuration_tools)

        threshBox, setThresh = InterfaceTools.build_min_max(
            self.CONFIG_segmentThresholdRange, step=5.0, decimals=2, lb=-4000, hb=4000, units=""
        )

        def current_index_changed(string):
            if string == BoneSegmentationLowerBound.MANUAL:
                setThresh([600.0, 3071.0], enabled=True)
            elif string == BoneSegmentationLowerBound.CLINICAL:
                setThresh([650.0, 3071.0], enabled=False)
            elif string == BoneSegmentationLowerBound.CONE_BEAM:
                setThresh([750.0, 3071.0], enabled=False)

        presets = InterfaceTools.build_combo_box(
            items=[BoneSegmentationLowerBound.MANUAL, BoneSegmentationLowerBound.CLINICAL, BoneSegmentationLowerBound.CONE_BEAM],
            current_index_changed=current_index_changed,
        )

        self.autoSegmentGroupBox = qt.QGroupBox("Auto segmenting (Volume mode only)")
        group_layout = qt.QFormLayout(self.autoSegmentGroupBox)
        group_layout.addRow("Presets", presets)
        group_layout.addRow("Otsu bone-threshold range", threshBox)
        layout.addRow(self.autoSegmentGroupBox)

        def set_axis(a):
            self.CONFIG_rayCastAxis = a
            lm = slicer.app.layoutManager()
            if lm and lm.threeDWidget(0):
                lm.threeDWidget(0).threeDView().lookFromViewAxis(a)

        dirBox = qt.QVBoxLayout()
        row1 = qt.QHBoxLayout()
        row1.addStretch()
        row1.addWidget(InterfaceTools.build_radio_button("R", lambda: set_axis(ctk.ctkAxesWidget.Right), width=100))
        row1.addWidget(InterfaceTools.build_radio_button("A", lambda: set_axis(ctk.ctkAxesWidget.Anterior), width=100))
        row1.addWidget(InterfaceTools.build_radio_button("S", lambda: set_axis(ctk.ctkAxesWidget.Superior), width=100))
        row2 = qt.QHBoxLayout()
        row2.addStretch()
        row2.addWidget(InterfaceTools.build_radio_button("L", lambda: set_axis(ctk.ctkAxesWidget.Left), width=100, checked=True))
        row2.addWidget(InterfaceTools.build_radio_button("P", lambda: set_axis(ctk.ctkAxesWidget.Posterior), width=100))
        row2.addWidget(InterfaceTools.build_radio_button("I", lambda: set_axis(ctk.ctkAxesWidget.Inferior), width=100))
        dirBox.addLayout(row1)
        dirBox.addLayout(row2)

        airBox = qt.QHBoxLayout()

        def set_air(mm):
            self.CONFIG_mmOfAirPastBone = mm

        airBox.addStretch()
        airBox.addWidget(InterfaceTools.build_spin_box(0.0, 1000.0, decimals=2, click=set_air, step=0.1, initial=self.CONFIG_mmOfAirPastBone, width=260))
        airBox.addWidget(InterfaceTools.build_label("mm", width=30))

        roiBox, _ = InterfaceTools.build_min_max(self.CONFIG_regionOfInterest, step=1.0, decimals=0, lb=-1000, hb=1000, units="units")

        group_box = qt.QGroupBox("Ray-casting")
        group_layout = qt.QFormLayout(group_box)
        group_layout.addRow("Cast direction: ", dirBox)
        group_layout.addRow("Air allowance after bone: ", airBox)
        group_layout.addRow("Casting bounds (along cast direction):", roiBox)
        layout.addRow(InterfaceTools.build_vertical_space())
        layout.addRow(group_box)

        skullBox, setSkullBoxes = InterfaceTools.build_min_max(self.CONFIG_minMaxSkullThickness)
        airCellBox, setAirBoxes = InterfaceTools.build_min_max(self.CONFIG_minMaxAirCell)

        def pick_depth_preset(string):
            if string == BoneDepthMappingPresets.MANUAL:
                setSkullBoxes(enabled=True)
                setAirBoxes(enabled=True)
            elif string == BoneDepthMappingPresets.BCI601:
                setSkullBoxes([0.0, 8.7], enabled=False)
                setAirBoxes([0.0, 4.0], enabled=False)
            elif string == BoneDepthMappingPresets.BCI602:
                setSkullBoxes([0.0, 4.5], enabled=False)
                setAirBoxes([0.0, 4.0], enabled=False)

        comboBox = InterfaceTools.build_combo_box(
            items=[BoneDepthMappingPresets.MANUAL, BoneDepthMappingPresets.BCI601, BoneDepthMappingPresets.BCI602],
            current_index_changed=pick_depth_preset,
        )

        group_box = qt.QGroupBox("Depth mapping")
        g_layout = qt.QFormLayout(group_box)
        g_layout.addRow("Depth preset: ", comboBox)
        g_layout.addRow("Thickness depth: ", skullBox)
        g_layout.addRow("Air cell depth: ", airCellBox)
        layout.addRow(InterfaceTools.build_vertical_space())
        layout.addRow(group_box)

        def quality_index_changed(string):
            if string == BoneThicknessMappingQuality.VERY_LOW:
                self.CONFIG_precision = 4.0
            elif string == BoneThicknessMappingQuality.LOW:
                self.CONFIG_precision = 2.0
            elif string == BoneThicknessMappingQuality.MEDIUM:
                self.CONFIG_precision = 1.0
            elif string == BoneThicknessMappingQuality.HIGH:
                self.CONFIG_precision = 0.50
            elif string == BoneThicknessMappingQuality.VERY_HIGH:
                self.CONFIG_precision = 0.25
            elif string == BoneThicknessMappingQuality.EXTREME:
                self.CONFIG_precision = 0.125

        comboBox = qt.QComboBox()
        comboBox.addItems([
            BoneThicknessMappingQuality.VERY_LOW,
            BoneThicknessMappingQuality.LOW,
            BoneThicknessMappingQuality.MEDIUM,
            BoneThicknessMappingQuality.HIGH,
            BoneThicknessMappingQuality.VERY_HIGH,
            BoneThicknessMappingQuality.EXTREME,
        ])
        comboBox.setCurrentIndex(2)
        comboBox.setFixedWidth(350)
        comboBox.connect("currentIndexChanged(QString)", quality_index_changed)
        box = qt.QHBoxLayout()
        box.addStretch()
        box.addWidget(comboBox)

        group_box = qt.QGroupBox("Rendering")
        g_layout = qt.QFormLayout(group_box)
        g_layout.addRow("Render quality: ", box)
        layout.addRow(InterfaceTools.build_vertical_space())
        layout.addRow(group_box)

        layout.addRow(InterfaceTools.build_vertical_space())
        layout.setMargin(10)
        return self.configuration_tools

    def build_execution_tools(self):
        self.executeButton = qt.QPushButton("Execute")
        self.executeButton.setFixedHeight(36)
        self.executeButton.connect("clicked(bool)", self.click_execute)

        self.statusLabel = qt.QLabel("Status: ")
        self.statusLabel.enabled = False

        self.progressBar = qt.QProgressBar()
        self.progressBar.setFixedHeight(36)
        self.progressBar.minimum = 0
        self.progressBar.maximum = 100
        self.progressBar.value = 0
        self.progressBar.setVisible(False)

        layout = qt.QVBoxLayout()
        layout.addWidget(self.build_configuration_tools())
        layout.addWidget(self.statusLabel)
        layout.addWidget(self.executeButton)
        layout.addWidget(self.progressBar)
        layout.setMargin(10)
        return layout

    def build_result_tools(self):
        self.resultSection = InterfaceTools.build_frame()

        self.displayThicknessSelector = InterfaceTools.build_radio_button(
            BoneThicknessMappingType.THICKNESS, self.click_result_radio, checked=True
        )
        self.displayFirstAirCellSelector = InterfaceTools.build_radio_button(
            BoneThicknessMappingType.AIR_CELL, self.click_result_radio
        )

        box = qt.QVBoxLayout()
        box.addWidget(self.displayThicknessSelector)
        box.addWidget(self.displayFirstAirCellSelector)

        self.displayScalarBarCheckbox = qt.QCheckBox()
        self.displayScalarBarCheckbox.checked = True
        self.displayScalarBarCheckbox.connect("stateChanged(int)", self.click_toggle_scalar_bar)

        form = qt.QFormLayout(self.resultSection)
        form.addRow("Map Display: ", box)
        form.addRow("Display Scalar Bar: ", self.displayScalarBarCheckbox)
        form.setContentsMargins(10, 8, 10, 14)

        layout = qt.QVBoxLayout()
        layout.addWidget(self.resultSection)
        layout.setContentsMargins(12, 0, 12, 10)
        return layout

    def get_active_input_node(self):
        if self.inputMode == BoneThicknessMappingInputMode.MODEL:
            return self.modelSelector.currentNode() if self.modelSelector is not None else None
        return self.volumeSelector.currentNode() if self.volumeSelector is not None else None

    def click_input_mode(self, mode):
        if self.state is BoneThicknessMappingState.EXECUTING:
            return
        self.inputMode = mode
        isVolume = (mode == BoneThicknessMappingInputMode.VOLUME)
        if self.volumeRowWidget is not None:
            self.volumeRowWidget.setVisible(isVolume)
        if self.modelRowWidget is not None:
            self.modelRowWidget.setVisible(not isVolume)
        if self.autoSegmentGroupBox is not None:
            self.autoSegmentGroupBox.enabled = isVolume
        self.status = "READY" if self.get_active_input_node() is not None else "WAITING"
        self.update_all()

    def update_all(self):
        self.update_input_tools()
        self.update_execution_tools()
        self.update_results()

    def update_input_tools(self):
        if self.volumeSelector is None or self.modelSelector is None or self.infoLabel is None:
            return
        isExecuting = (self.state is BoneThicknessMappingState.EXECUTING)
        if self.inputModeVolumeRadio is not None:
            self.inputModeVolumeRadio.enabled = not isExecuting
        if self.inputModeModelRadio is not None:
            self.inputModeModelRadio.enabled = not isExecuting
        if self.autoSegmentGroupBox is not None:
            self.autoSegmentGroupBox.enabled = (
                not isExecuting and self.inputMode == BoneThicknessMappingInputMode.VOLUME
            )

        currentNode = self.get_active_input_node()
        if currentNode is None:
            self.volumeSelector.enabled = not isExecuting
            self.modelSelector.enabled = not isExecuting
            self.infoLabel.text = "Dimensions: " if self.inputMode == BoneThicknessMappingInputMode.VOLUME else "Mesh info: "
            self.infoLabel.enabled = False
            if not isExecuting:
                self.state = BoneThicknessMappingState.WAITING
        else:
            self.infoLabel.enabled = True
            if self.inputMode == BoneThicknessMappingInputMode.VOLUME:
                imageData = currentNode.GetImageData()
                dims = imageData.GetDimensions() if imageData is not None else "N/A"
                self.infoLabel.text = "Dimensions: " + str(dims)
            else:
                polyData = currentNode.GetPolyData()
                if polyData is not None:
                    self.infoLabel.text = f"Mesh info: {polyData.GetNumberOfPoints()} points, {polyData.GetNumberOfCells()} cells"
                else:
                    self.infoLabel.text = "Mesh info: empty model"
            if self.state is BoneThicknessMappingState.WAITING:
                self.state = BoneThicknessMappingState.READY
            self.volumeSelector.enabled = not isExecuting
            self.modelSelector.enabled = not isExecuting

    def update_execution_tools(self):
        if self.executeButton is None or self.progressBar is None:
            return
        if self.state is BoneThicknessMappingState.WAITING:
            self.configuration_tools.enabled = True
            self.configuration_tools.collapsed = True
            self.executeButton.setVisible(True)
            self.executeButton.enabled = False
            self.progressBar.setVisible(False)
            self.progressBar.value = 0
            self.statusLabel.enabled = False
            self.statusLabel.text = "Status: WAITING"
        elif self.state is BoneThicknessMappingState.READY:
            self.configuration_tools.enabled = True
            self.executeButton.setVisible(True)
            self.executeButton.enabled = True
            self.progressBar.setVisible(False)
            self.progressBar.value = 0
            self.statusLabel.enabled = True
            self.statusLabel.text = "Status: " + (str(self.status) if self.status not in (None, "N/A") else "READY")
        elif self.state is BoneThicknessMappingState.EXECUTING:
            self.configuration_tools.enabled = False
            self.configuration_tools.collapsed = True
            self.executeButton.setVisible(False)
            self.executeButton.enabled = False
            self.progressBar.setVisible(True)
            self.progressBar.value = self.progress
            self.statusLabel.enabled = True
            self.statusLabel.text = "Status: " + str(self.status)

    def update_results(self):
        if self.resultSection is None:
            return
        hasResults = (
            self.thicknessScalarArray is not None
            and self.airCellScalarArray is not None
            and self.modelNode is not None
            and self.state is not BoneThicknessMappingState.EXECUTING
        )
        self.resultSection.enabled = hasResults

    def update_status(self, text=None, progress=None):
        if text is not None:
            print(text)
            self.status = str(text)
        if progress is not None:
            self.progress = progress
        self.update_all()
        slicer.app.processEvents()

    def click_input_selector(self):
        currentNode = self.get_active_input_node()
        if currentNode is not None:
            if self.inputMode == BoneThicknessMappingInputMode.VOLUME:
                BoneThicknessMappingLogic.update_input_volume(currentNode.GetID())
            else:
                BoneThicknessMappingLogic.reset_view(self.CONFIG_rayCastAxis)
            if self.state is not BoneThicknessMappingState.EXECUTING:
                self.status = "READY"
        self.update_all()

    def click_execute(self):
        inputNode = self.get_active_input_node()
        if self.state is not BoneThicknessMappingState.READY or inputNode is None:
            return
        self.thicknessScalarArray = None
        self.airCellScalarArray = None
        self.modelNode = None
        self.state = BoneThicknessMappingState.EXECUTING
        self.update_status(text="Initializing execution..", progress=0)

        try:
            BoneThicknessMappingLogic.reset_view(self.CONFIG_rayCastAxis)
            BoneThicknessMappingLogic.clear_3d_view()
            BoneThicknessMappingLogic.set_scalar_colour_bar_state(0)

            if self.inputMode == BoneThicknessMappingInputMode.VOLUME:
                self.modelPolyData, self.segmentationBounds = BoneThicknessMappingLogic.process_segmentation(
                    threshold_range=self.CONFIG_segmentThresholdRange,
                    image=inputNode,
                    axis=self.CONFIG_rayCastAxis,
                    update_status=self.update_status,
                )
            else:
                self.modelPolyData, self.segmentationBounds = BoneThicknessMappingLogic.extract_model_polydata(
                    input_model_node=inputNode,
                    axis=self.CONFIG_rayCastAxis,
                    update_status=self.update_status,
                )

            self.topLayerPolyData, self.hitPointList = BoneThicknessMappingLogic.rainfall_quad_cast(
                poly_data=self.modelPolyData,
                seg_bounds=self.segmentationBounds,
                cast_axis=self.CONFIG_rayCastAxis,
                precision=self.CONFIG_precision,
                region_of_interest=self.CONFIG_regionOfInterest,
                update_status=self.update_status,
            )
            self.modelNode = BoneThicknessMappingLogic.build_model(
                poly_data=self.topLayerPolyData,
                update_status=self.update_status,
            )
            self.thicknessScalarArray, self.airCellScalarArray = BoneThicknessMappingLogic.ray_cast_color_thickness(
                poly_data=self.modelPolyData,
                hit_point_list=self.hitPointList,
                cast_axis=self.CONFIG_rayCastAxis,
                seg_bounds=self.segmentationBounds,
                mm_of_air_past_bone=self.CONFIG_mmOfAirPastBone,
                update_status=self.update_status,
            )
            self.thicknessColourNode, self.airCellColourNode = BoneThicknessMappingLogic.build_color_table_nodes(
                minmax_thickness=self.CONFIG_minMaxSkullThickness,
                minmax_air_cell=self.CONFIG_minMaxAirCell,
            )
            self.click_result_radio()
            self.status = "READY (Last run completed)"
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.status = f"Error: {e}"
        finally:
            if self.get_active_input_node() is not None:
                self.state = BoneThicknessMappingState.READY
            else:
                self.state = BoneThicknessMappingState.WAITING
            self.progress = 0
            self.update_all()
            slicer.app.processEvents()

    def click_result_radio(self):
        if self.thicknessScalarArray is None or self.airCellScalarArray is None or self.modelNode is None:
            return
        if self.displayThicknessSelector.isChecked():
            scalar = self.thicknessScalarArray
            scalarName = BoneThicknessMappingType.THICKNESS
            colourNode = self.thicknessColourNode
        elif self.displayFirstAirCellSelector.isChecked():
            scalar = self.airCellScalarArray
            scalarName = BoneThicknessMappingType.AIR_CELL
            colourNode = self.airCellColourNode
        else:
            return

        colourNodeId = colourNode.GetID() if colourNode is not None else None
        self.topLayerPolyData.GetPointData().SetScalars(scalar)
        self.topLayerPolyData.Modified()

        displayNode = self.modelNode.GetDisplayNode()
        if displayNode is not None and colourNodeId is not None:
            displayNode.SetActiveScalarName(scalarName)
            displayNode.SetAndObserveColorNodeID(colourNodeId)
            displayNode.ScalarVisibilityOn()
            displayNode.SetScalarRangeFlag(slicer.vtkMRMLDisplayNode.UseColorNodeScalarRange)

        showBar = 1 if self.displayScalarBarCheckbox.isChecked() else 0
        BoneThicknessMappingLogic.set_scalar_colour_bar_state(showBar, colourNodeId, self.modelNode)

    def click_toggle_scalar_bar(self, state):
        if state == 0:
            BoneThicknessMappingLogic.set_scalar_colour_bar_state(0, None, self.modelNode)
        else:
            if self.displayThicknessSelector.isChecked():
                BoneThicknessMappingLogic.set_scalar_colour_bar_state(1, self.thicknessColourNode, self.modelNode)
            elif self.displayFirstAirCellSelector.isChecked():
                BoneThicknessMappingLogic.set_scalar_colour_bar_state(1, self.airCellColourNode, self.modelNode)

    def release_memory(self):
        self.infoLabel = None
        self.inputModeVolumeRadio = None
        self.inputModeModelRadio = None
        self.volumeSelector = None
        self.modelSelector = None
        self.volumeRowWidget = None
        self.modelRowWidget = None
        self.autoSegmentGroupBox = None
        self.configuration_tools = None
        self.statusLabel = None
        self.executeButton = None
        self.progressBar = None
        self.resultSection = None
        self.displayThicknessSelector = None
        self.displayFirstAirCellSelector = None
        self.displayScalarBarCheckbox = None

        self.CONFIG_precision = None
        self.CONFIG_rayCastAxis = None
        self.CONFIG_segmentThresholdRange = None
        self.CONFIG_regionOfInterest = None
        self.CONFIG_minMaxAirCell = None
        self.CONFIG_minMaxSkullThickness = None
        self.CONFIG_mmOfAirPastBone = None

        self.thicknessScalarArray, self.airCellScalarArray = None, None
        self.thicknessColourNode, self.airCellColourNode = None, None
        self.modelPolyData = None
        self.segmentationBounds = None
        self.topLayerPolyData = None
        self.hitPointList = None
        self.modelNode = None


class BoneThicknessMappingLogic(ScriptedLoadableModuleLogic):
    @staticmethod
    def update_input_volume(volume_id):
        lm = slicer.app.layoutManager()
        if lm is None:
            return
        for c in ["Red", "Yellow", "Green"]:
            sw = lm.sliceWidget(c)
            if sw is not None:
                sw.sliceLogic().GetSliceCompositeNode().SetBackgroundVolumeID(volume_id)
        logic = lm.mrmlSliceLogics()
        if logic is not None:
            for i in range(logic.GetNumberOfItems()):
                logic.GetItemAsObject(i).FitSliceToAll()

    @staticmethod
    def reset_view(axis):
        m = slicer.app.layoutManager()
        if m is None:
            return
        m.setLayout(16)
        w = m.threeDWidget(0)
        if w is not None:
            view = w.threeDView()
            view.lookFromViewAxis(axis)
            view.renderWindow().GetRenderers().GetFirstRenderer().ResetCamera()

    @staticmethod
    def clear_3d_view():
        for n in slicer.mrmlScene.GetNodesByClass("vtkMRMLModelNode"):
            if n.GetDisplayNode():
                n.GetDisplayNode().SetVisibility(0)
        for n in slicer.mrmlScene.GetNodesByClass("vtkMRMLSegmentationNode"):
            if n.GetDisplayNode():
                n.GetDisplayNode().SetVisibility(0)
        v = slicer.mrmlScene.GetFirstNodeByName("View1")
        if v is not None:
            v.SetBoxVisible(False)
            v.SetAxisLabelsVisible(False)

    @staticmethod
    def extract_model_polydata(input_model_node, axis, update_status):
        update_status(text="Reading input 3D model...", progress=10)
        sourcePolyData = input_model_node.GetPolyData()
        if sourcePolyData is None or sourcePolyData.GetNumberOfCells() == 0:
            raise ValueError("Selected input model has no geometry.")

        polyData = vtk.vtkPolyData()
        parentTransform = input_model_node.GetParentTransformNode()
        if parentTransform is not None:
            generalTransform = vtk.vtkGeneralTransform()
            parentTransform.GetTransformToWorld(generalTransform)
            transformFilter = vtk.vtkTransformPolyDataFilter()
            transformFilter.SetInputData(sourcePolyData)
            transformFilter.SetTransform(generalTransform)
            transformFilter.Update()
            polyData.DeepCopy(transformFilter.GetOutput())
        else:
            polyData.DeepCopy(sourcePolyData)

        if input_model_node.GetDisplayNode() is not None:
            input_model_node.GetDisplayNode().SetVisibility(1)

        bounds = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        polyData.GetBounds(bounds)
        BoneThicknessMappingLogic.reset_view(axis)
        update_status(text="Input 3D model ready...", progress=18)
        return polyData, bounds

    @staticmethod
    def process_segmentation(threshold_range, image, axis, update_status):
        update_status(text="Rotating views to volume plane...", progress=2)
        manager = slicer.app.layoutManager()
        if manager is not None:
            for name in manager.sliceViewNames():
                widget = manager.sliceWidget(name)
                if widget is not None:
                    node = widget.mrmlSliceNode()
                    node.RotateToVolumePlane(image)

        update_status(text="Creating segmentation...", progress=5)
        segmentationNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentationNode")
        segmentationNode.CreateDefaultDisplayNodes()
        segmentationNode.SetReferenceImageGeometryParameterFromVolumeNode(image)
        segmentId = segmentationNode.GetSegmentation().AddEmptySegment("Bone")
        segmentationNode.GetSegmentation().GetSegment(segmentId).SetColor([0.9, 0.8, 0.7])

        update_status(text="Starting segmentation editor...", progress=6)
        segmentEditorWidget = slicer.qMRMLSegmentEditorWidget()
        segmentEditorWidget.setMRMLScene(slicer.mrmlScene)
        segmentEditorNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLSegmentEditorNode")
        segmentEditorWidget.setMRMLSegmentEditorNode(segmentEditorNode)
        segmentEditorWidget.setSegmentationNode(segmentationNode)
        segmentEditorWidget.setMasterVolumeNode(image)

        try:
            update_status(text="Processing threshold segmentation...", progress=8)
            segmentEditorWidget.setActiveEffectByName("Threshold")
            effect = segmentEditorWidget.activeEffect()
            if effect is not None:
                effect.setParameter("MinimumThreshold", str(threshold_range[0]))
                effect.setParameter("MaximumThreshold", str(threshold_range[1]))
                effect.self().onApply()

            update_status(text="Processing smoothing segmentation...", progress=10)
            segmentEditorWidget.setActiveEffectByName("Smoothing")
            effect = segmentEditorWidget.activeEffect()
            if effect is not None:
                effect.setParameter("SmoothingMethod", "MORPHOLOGICAL_OPENING")
                effect.setParameter("KernelSizeMm", 0.5)
                effect.self().onApply()

            update_status(text="Processing island segmentation...", progress=11)
            segmentEditorWidget.setActiveEffectByName("Islands")
            effect = segmentEditorWidget.activeEffect()
            if effect is not None:
                effect.setParameter("Operation", "KEEP_LARGEST_ISLAND")
                effect.setParameter("MinimumSize", 1000)
                effect.self().onApply()
        finally:
            update_status(text="Cleaning up...", progress=13)
            segmentEditorWidget.setActiveEffectByName(None)
            segmentEditorWidget.setMasterVolumeNode(None)
            segmentEditorWidget.setSegmentationNode(None)
            slicer.mrmlScene.RemoveNode(segmentEditorNode)
            segmentEditorWidget.deleteLater()

        update_status(text="Rendering...", progress=15)
        segmentationNode.CreateClosedSurfaceRepresentation()
        BoneThicknessMappingLogic.reset_view(axis)

        bounds = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        segmentationNode.GetBounds(bounds)

        update_status(text="Retrieving surface mesh...", progress=18)
        polyData = vtk.vtkPolyData()
        segmentationNode.GetClosedSurfaceRepresentation(segmentId, polyData)

        return polyData, bounds

    @staticmethod
    def determine_cast_axis_index(cast_axis):
        if cast_axis in [ctk.ctkAxesWidget.Right, ctk.ctkAxesWidget.Left]:
            return 0
        if cast_axis in [ctk.ctkAxesWidget.Anterior, ctk.ctkAxesWidget.Posterior]:
            return 1
        if cast_axis in [ctk.ctkAxesWidget.Superior, ctk.ctkAxesWidget.Inferior]:
            return 2
        return None

    @staticmethod
    def rainfall_quad_cast(poly_data, seg_bounds, cast_axis, precision, region_of_interest, update_status):
        update_status(text="Building intersection object tree...", progress=41)
        bspTree = vtk.vtkModifiedBSPTree()
        bspTree.SetDataSet(poly_data)
        bspTree.BuildLocator()

        update_status(text="Calculating segmentation dimensions...", progress=42)
        negated = 1 if cast_axis in [ctk.ctkAxesWidget.Right, ctk.ctkAxesWidget.Anterior, ctk.ctkAxesWidget.Superior] else -1
        castIndex = BoneThicknessMappingLogic.determine_cast_axis_index(cast_axis)
        castPlaneIndices = [0, 1, 2]
        castPlaneIndices.remove(castIndex)

        update_status(text="Calculating segmentation cast-plane...", progress=43)
        depthIncrements = [seg_bounds[castIndex * 2], seg_bounds[castIndex * 2 + 1]]
        if negated == 1:
            depthIncrements.reverse()
        horizontalIncrements = [seg_bounds[castPlaneIndices[0] * 2], seg_bounds[castPlaneIndices[0] * 2 + 1]]
        verticalIncrements = [seg_bounds[castPlaneIndices[1] * 2], seg_bounds[castPlaneIndices[1] * 2 + 1]]
        castPlaneIncrements = [
            max(1, int(abs(horizontalIncrements[0] - horizontalIncrements[1]) / precision)),
            max(1, int(abs(verticalIncrements[0] - verticalIncrements[1]) / precision)),
        ]

        def build_ray(i, j):
            p1 = [0.0, 0.0, 0.0]
            p1[castIndex] = depthIncrements[0] + negated * 100.0
            p1[castPlaneIndices[0]] = horizontalIncrements[0] + i * precision
            p1[castPlaneIndices[1]] = verticalIncrements[0] + j * precision
            p2 = p1[:]
            p2[castIndex] = depthIncrements[1] - negated * 100.0
            return p1, p2

        update_status(text="Casting " + str(castPlaneIncrements[0] * castPlaneIncrements[1]) + " rays...", progress=44)
        startTime = time.time()
        points, temporaryHitPoint = vtk.vtkPoints(), [0.0, 0.0, 0.0]
        hitPointMatrix = [[None for _ in range(castPlaneIncrements[1])] for _ in range(castPlaneIncrements[0])]
        for i in range(len(hitPointMatrix)):
            for j in range(len(hitPointMatrix[i])):
                start, end = build_ray(i, j)
                res = bspTree.IntersectWithLine(
                    start, end, 0, vtk.reference(0), temporaryHitPoint, [0.0, 0.0, 0.0], vtk.reference(0), vtk.reference(0)
                )
                if res != 0 and region_of_interest[0] <= temporaryHitPoint[castIndex] < region_of_interest[1]:
                    temporaryHitPoint[castIndex] += 0.3 * negated
                    hitPointMatrix[i][j] = HitPoint(points.InsertNextPoint(temporaryHitPoint), temporaryHitPoint[:])

        update_status(text="Forming top layer polygons", progress=64)
        cells = vtk.vtkCellArray()
        for i in range(len(hitPointMatrix) - 1):
            for j in range(len(hitPointMatrix[i]) - 1):
                hitPoints = [hitPointMatrix[i][j], hitPointMatrix[i + 1][j], hitPointMatrix[i + 1][j + 1], hitPointMatrix[i][j + 1]]
                if None in hitPoints:
                    continue
                p0 = numpy.array(hitPoints[0].point, dtype=float)
                p1 = numpy.array(hitPoints[1].point, dtype=float)
                p2 = numpy.array(hitPoints[2].point, dtype=float)
                p3 = numpy.array(hitPoints[3].point, dtype=float)

                d1 = numpy.linalg.norm(p0 - p1)
                d2 = numpy.linalg.norm(p0 - p2)
                d3 = numpy.linalg.norm(p0 - p3)
                m = precision * 6.0
                if d1 > m or d2 > m or d3 > m:
                    continue

                rawNormal = numpy.cross(p1 - p0, p2 - p0)
                normMag = numpy.linalg.norm(rawNormal)
                if normMag > 1e-12:
                    hitPointMatrix[i][j].normal = (rawNormal / normMag).tolist()
                else:
                    hitPointMatrix[i][j].normal = [0.0, 0.0, 1.0]

                cells.InsertNextCell(4, [p.pid for p in hitPoints])

        update_status(
            text="Finished ray-casting in " + str("%.1f" % (time.time() - startTime)) + "s, found " + str(cells.GetNumberOfCells()) + " cells...",
            progress=80,
        )

        topLayerPolyData = vtk.vtkPolyData()
        topLayerPolyData.SetPoints(points)
        topLayerPolyData.SetPolys(cells)
        topLayerPolyData.Modified()
        return topLayerPolyData, [p for d0 in hitPointMatrix for p in d0 if p is not None]

    @staticmethod
    def build_model(poly_data, update_status):
        update_status(text="Rendering top layer...", progress=20)
        modelNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode")
        modelNode.SetAndObservePolyData(poly_data)
        modelNode.CreateDefaultDisplayNodes()
        modelDisplayNode = modelNode.GetModelDisplayNode()
        if modelDisplayNode is not None:
            modelDisplayNode.SetFrontfaceCulling(0)
            modelDisplayNode.SetBackfaceCulling(0)
        update_status(text="Top layer rendered...", progress=40)
        return modelNode

    @staticmethod
    def ray_cast_color_thickness(poly_data, hit_point_list, cast_axis, seg_bounds, mm_of_air_past_bone, update_status):
        update_status(text="Building static cell locator...", progress=81)
        cellLocator = vtk.vtkStaticCellLocator()
        cellLocator.SetDataSet(poly_data)
        cellLocator.BuildLocator()

        total = len(hit_point_list)
        update_status(text="Calculating thickness (may take long, " + str(total) + " rays)...", progress=82)
        startTime = time.time()

        def init_array(name):
            a = vtk.vtkFloatArray()
            a.SetName(name)
            return a

        def calculate_distance(point1, point2):
            d = numpy.linalg.norm(numpy.array(point1, dtype=float) - numpy.array(point2, dtype=float))
            return float(d)

        def interpret_distance(points):
            firstIn, lastOut = points[0], points[1]
            if len(points) > 2:
                for inOutPair in zip(*[iter(points[2:])] * 2):
                    if calculate_distance(lastOut[1], inOutPair[0][1]) < mm_of_air_past_bone:
                        lastOut = inOutPair[1]
                return calculate_distance(firstIn[1], lastOut[1])
            return calculate_distance(firstIn[1], points[-1][1])

        skullThicknessArray = init_array(BoneThicknessMappingType.THICKNESS)
        airCellDistanceArray = init_array(BoneThicknessMappingType.AIR_CELL)
        tol, pCoords, subId = 0.000, [0.0, 0.0, 0.0], vtk.reference(0)
        cellsOfIntersection = vtk.vtkIdList()

        diag = numpy.linalg.norm([
            seg_bounds[1] - seg_bounds[0],
            seg_bounds[3] - seg_bounds[2],
            seg_bounds[5] - seg_bounds[4],
        ])
        stretchFactor = max(100.0, float(diag) * 1.5)

        for i, hitPoint in enumerate(hit_point_list):
            start = [
                hitPoint.point[0] + hitPoint.normal[0] * stretchFactor,
                hitPoint.point[1] + hitPoint.normal[1] * stretchFactor,
                hitPoint.point[2] + hitPoint.normal[2] * stretchFactor,
            ]
            end = [
                hitPoint.point[0] - hitPoint.normal[0] * stretchFactor,
                hitPoint.point[1] - hitPoint.normal[1] * stretchFactor,
                hitPoint.point[2] - hitPoint.normal[2] * stretchFactor,
            ]
            cellLocator.FindCellsAlongLine(start, end, tol, cellsOfIntersection)
            distances = []
            for cellIndex in range(cellsOfIntersection.GetNumberOfIds()):
                t = vtk.reference(0.0)
                p = [0.0, 0.0, 0.0]
                if poly_data.GetCell(cellsOfIntersection.GetId(cellIndex)).IntersectWithLine(start, end, tol, t, p, pCoords, subId) and 0.0 <= t.get() <= 1.0:
                    distances.append([float(t.get()), p[:]])
            if len(distances) >= 2:
                distances = sorted(distances, key=lambda kv: kv[0])
                skullThicknessArray.InsertTuple1(hitPoint.pid, interpret_distance(distances))
                airCellDistanceArray.InsertTuple1(hitPoint.pid, calculate_distance(distances[0][1], distances[1][1]))
            else:
                skullThicknessArray.InsertTuple1(hitPoint.pid, 0.0)
                airCellDistanceArray.InsertTuple1(hitPoint.pid, 0.0)
            if total > 0 and i % 200 == 0:
                update_status(text=f"Calculating thickness (~{i} of {total} rays)", progress=82 + int(round((i * 1.0 / total) * 18.0)))

        update_status(text="Finished thickness calculation in " + str("%.1f" % (time.time() - startTime)) + "s...", progress=100)
        return skullThicknessArray, airCellDistanceArray

    @staticmethod
    def build_color_table_node(name, num_colors, range_min=0.0, range_max=10.0):
        numColors = max(2, int(num_colors))
        table = slicer.vtkMRMLColorTableNode()
        table.SetName(name)
        table.SetHideFromEditors(0)
        table.SetTypeToFile()
        table.NamesInitialisedOff()
        table.SetNumberOfColors(numColors)
        table.GetLookupTable().SetTableRange(float(range_min), float(range_max))
        table.NamesInitialisedOn()
        slicer.mrmlScene.AddNode(table)
        return table

    @staticmethod
    def build_color_table_nodes(minmax_thickness, minmax_air_cell, gradient_scale_factor=10.0):
        def calculate_and_set_colour(table, index, hue=0.0, sat=1.0, val=1.0):
            rgb = colorsys.hsv_to_rgb(hue, sat, val)
            table.SetColor(index, f"{index / gradient_scale_factor:.1f} mm", rgb[0], rgb[1], rgb[2], 1.0)

        def p(lhs, rhs, base):
            denom = float(rhs - base)
            if abs(denom) < 1e-12:
                return 0.0
            return float(lhs - base) / denom

        ix = [
            max(0, int(minmax_thickness[0] * gradient_scale_factor)),
            max(1, int(minmax_thickness[1] * gradient_scale_factor) + 1),
        ]
        thicknessTableNode = BoneThicknessMappingLogic.build_color_table_node(
            "ThicknessColorMap", ix[-1], 0.0, float(minmax_thickness[1])
        )
        for i in range(min(ix[0], ix[-1] - 1), ix[-1]):
            calculate_and_set_colour(thicknessTableNode, i, hue=p(i, ix[-1], ix[0]) * 0.278, sat=0.9, val=0.9)

        iy = [
            max(0, int(minmax_air_cell[0] * gradient_scale_factor)),
            max(1, int(minmax_air_cell[1] * gradient_scale_factor) + 1),
        ]
        airCellTableNode = BoneThicknessMappingLogic.build_color_table_node(
            "AirCellColorMap", iy[-1], 0.0, float(minmax_air_cell[1])
        )
        for i in range(min(iy[0], iy[-1] - 1), iy[-1]):
            calculate_and_set_colour(airCellTableNode, i, hue=0.696 - p(i, iy[-1], iy[0]) * 0.571, sat=0.9, val=0.9)

        return thicknessTableNode, airCellTableNode

    @staticmethod
    def set_scalar_colour_bar_state(state, color_node=None, displayable_node=None):
        if displayable_node is None:
            return
        colorLegendNode = slicer.modules.colors.logic().GetColorLegendDisplayNode(displayable_node)
        if colorLegendNode is None:
            if state == 0:
                return
            colorLegendNode = slicer.modules.colors.logic().AddDefaultColorLegendDisplayNode(displayable_node)
        if colorLegendNode is None:
            return

        if color_node is not None and hasattr(colorLegendNode, "SetAndObserveColorNodeID"):
            colorNodeId = color_node.GetID() if hasattr(color_node, "GetID") else str(color_node)
            if colorNodeId:
                colorLegendNode.SetAndObserveColorNodeID(colorNodeId)

        if hasattr(colorLegendNode, "SetUseColorNamesForLabels"):
            colorLegendNode.SetUseColorNamesForLabels(False)
        elif hasattr(colorLegendNode, "SetUseColorNamesForLables"):
            colorLegendNode.SetUseColorNamesForLables(False)

        if hasattr(colorLegendNode, "SetLabelFormat"):
            colorLegendNode.SetLabelFormat("%.1f mm")
        if hasattr(colorLegendNode, "SetTitleText"):
            colorLegendNode.SetTitleText(displayable_node.GetName())
        if hasattr(colorLegendNode, "SetNumberOfLabels"):
            colorLegendNode.SetNumberOfLabels(5)

        colorLegendNode.SetVisibility(bool(state))
